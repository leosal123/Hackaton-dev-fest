# Eventos de traza de ejecución (SSE)

Contrato de los eventos que el panel consume en vivo. Los modelos viven en `backend/app/modules/trazas/domain/eventos.py` y se publican como componentes en `backend/openapi.json` (`PayloadInicio`, `PayloadPaso`, `PayloadFin`, `Herramienta`, `TokensEjecucion`, `EjecucionInicio`, `EjecucionPaso`, `EjecucionFin`). El endpoint `GET /api/panel/eventos` se implementa en A5 mediante streaming desde el repositorio de trazas. Las invariantes de cada payload se validan en los modelos.

## Trama

```
id: 42
event: ejecucion.paso
data: {"id":"3f9c1a7e","tienda":"a1b2c3d4e5f6","agente":"orquestador","modelo":"gemini-flash-lite","ms":640,"tokens":{"entrada":812,"salida":96},"estado":"ok","resumen":"2 propuestas registradas","paso":2,"ts":1767225600000,"herramientas":[{"nombre":"registrar_venta","estado":"propuesta","motivo":null},{"nombre":"registrar_fiado","estado":"propuesta","motivo":null}]}
```

- `id:` de la trama: `seq` entero monotónico por tienda (no es el `id` del payload). Sirve para reanudar con `Last-Event-ID`.
- `event:` `ejecucion.inicio`, `ejecucion.paso` o `ejecucion.fin`.
- `data:` JSON con el payload de ese tipo de evento.

## Modelo de ejecución

- `ejecucion.inicio` y `ejecucion.fin` abren y cierran la ejecución completa de un mensaje. Llevan `agente = null`, `modelo = null` y `paso = 0`. `fin` es definitivo.
- `ejecucion.paso` es la foto completa de un agente. `paso` es la posición del agente en la ejecución (1..n).
- Percepción y orquestador emiten primero `en_curso` (`ms = 0`, `tokens = null`) y luego el cierre con el mismo `paso`. Validador y persistencia emiten solo el cierre.
- Si el mensaje no trae media no hay paso de percepción. `omitido` queda para persistencia sin operaciones.
- El cliente hace upsert por `(id, paso)`. Un `inicio` repetido con el mismo `id` borra los pasos previos de esa ejecución.
- `id` de la ejecución: HMAC del id de mensaje de WhatsApp (estable entre reintentos). Si no hay `fin` ni eventos nuevos, el cliente muestra la ejecución como interrumpida.

## Payloads

Campos comunes: `id` (string, 1..64), `tienda` (id público, nunca el teléfono), `resumen` (máx. 300, de plantillas fijas: nunca texto del modelo, del usuario ni de excepciones) y `ts` (ms desde epoch).

| Campo | `ejecucion.inicio` | `ejecucion.paso` | `ejecucion.fin` |
|---|---|---|---|
| `agente` | null | `percepcion` \| `orquestador` \| `validador` \| `persistencia` | null |
| `modelo` | null | string en percepción y orquestador; null en validador y persistencia | null |
| `ms` | 0 | entero >= 0 | entero >= 0 (total) |
| `tokens` | null | `{entrada, salida}` o null | `{entrada, salida}` (total) |
| `estado` | `en_curso` | `en_curso` \| `ok` \| `omitido` \| `error` | `ok` \| `error` |
| `paso` | 0 | entero >= 1 | 0 |
| `herramientas` | null | ver abajo | null |

Invariantes de `ejecucion.paso`:

- `en_curso` solo en percepción y orquestador, con `ms = 0` y `tokens = null`.
- `omitido` solo en persistencia.
- Validador y persistencia no consumen tokens (`tokens = null`).
- `herramientas` solo viene en el cierre `ok` de orquestador y validador; en cualquier otro caso es null.

## Herramientas

`herramientas: [{nombre, estado, motivo}]`, sin argumentos. El orquestador y el validador la emiten con el mismo orden y longitud, así que se correlacionan por índice.

- `nombre`: una de las herramientas declaradas (`registrar_venta`, `registrar_fiado`, `registrar_abono`, `registrar_compra`, `registrar_gasto`, `ajustar_stock`, `crear_producto`, `consultar_tipo_boleta`, `pedir_confirmacion`, `responder`) o `desconocida`.
- `estado`: `propuesta` (orquestador), `aceptada` o `descartada` (validador).
- `motivo`: null salvo que `estado = descartada`; entonces es uno de `fuera_de_catalogo`, `cantidad_invalida`, `monto_invalido`, `datos_incompletos`, `herramienta_desconocida`, `limite_excedido`.

## Secuencia de ejemplo (mensaje con audio)

```
inicio                                   paso 0  en_curso
paso   percepcion   en_curso             paso 1  ms 0
paso   percepcion   ok                   paso 1  1840 ms  950/60 tokens
paso   orquestador  en_curso             paso 2  ms 0
paso   orquestador  ok                   paso 2  640 ms   812/96   [registrar_venta: propuesta, registrar_fiado: propuesta]
paso   validador    ok                   paso 3  2 ms              [registrar_venta: aceptada, registrar_fiado: descartada (fuera_de_catalogo)]
paso   persistencia ok                   paso 4  90 ms
fin                                      paso 0  ok  3100 ms  1762/156 tokens
```

Con un mensaje de solo texto no hay eventos de percepción.

## Fallos

Si un agente falla, su paso y el `fin` se emiten con `estado = error`. Un nuevo `inicio` con el mismo id sustituye la vista anterior. La recuperación automática tras una admisión parcial no está garantizada; véase `cola.md`.

## Almacenamiento y puerto de trazas

El módulo `backend/app/modules/trazas` expone en `application` las operaciones `iniciar(payload)`, `paso(payload)`, `finalizar(payload)` (devuelven el `seq` asignado) `leer_eventos(tienda, desde_id, limite)` (eventos con `seq` mayor que `desde_id`, en orden, hasta `limite`, con un tope de 500) y `desde_ultimas(tienda, n)` (el `seq` anterior al primer evento de las últimas `n` ejecuciones, o 0 si hay menos de `n`; sirve para reproducir las últimas 20 al conectar).

- El estado vive fuera del documento del negocio: `trazas/{tienda}` en Firestore (campos `seq` y el índice de ejecuciones, y la subcolección `eventos` con un documento por `seq`) o `backend/data/trazas.json` en local. Sobrevive a `/reiniciar`.
- Una transacción incrementa `seq` y escribe el evento. `tienda` es el id público; ningún evento contiene teléfonos.
- Se conservan las últimas 50 ejecuciones por tienda. Un `inicio` repetido con el mismo `id` no cuenta como otra ejecución.
- `tienda` debe tener el formato del id público (12 caracteres hexadecimales en minúscula) y cada método exige su tipo de payload.
- Si falta `PANEL_SECRETO` no existe id público: quien emite trazas debe omitirlas con una advertencia y seguir procesando el mensaje de WhatsApp.
- Los payloads se validan al construirlos con los modelos de `domain/eventos.py`; el puerto no acepta nada que no los cumpla.

## Endpoint (A5)

`GET /api/panel/eventos`

- Autenticación por cabecera `X-Panel-Token` (dueño, solo su tienda) o `X-Panel-Clave` (equipo, con `tienda` como query), con los mismos límites de fallos que `GET /api/panel`.
- Respuesta `text/event-stream`.
- Sin `Last-Event-ID`: al conectar reproduce las últimas 20 ejecuciones y luego sigue en vivo, en orden de `seq`.
- Con `Last-Event-ID: n`: reanuda con los eventos de `id` mayor que `n`.
- Latido cada 15 s como comentario SSE (`: ping`).

- El stream consulta el repositorio en lotes de 100 y espera 1 s cuando no quedan eventos. Revalida credenciales y generación del dueño al consultar; finaliza al detectar revocación, caducidad o desconexión. La clave de administrador exige seleccionar una tienda. El consumidor debe reconectar y enviar `Last-Event-ID` de esa misma tienda.
