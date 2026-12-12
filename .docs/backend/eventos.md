# Eventos de traza de ejecución (SSE)

Contrato de los eventos que el panel consume en vivo. Los modelos viven en `backend/eventos.py` y se publican como componentes en `backend/openapi.json` (`PayloadEjecucion`, `TokensEjecucion`, `EjecucionInicio`, `EjecucionPaso`, `EjecucionFin`). El endpoint `GET /api/panel/eventos` lo implementa la tarea A5; hoy solo existe el contrato.

## Trama

Cada evento es una trama SSE estándar:

```
id: 42
event: ejecucion.paso
data: {"id":"3f9c1a7e","tienda":"a1b2c3d4e5f6","agente":"orquestador","modelo":"gemini-flash-lite","ms":640,"tokens":{"entrada":812,"salida":96},"estado":"ok","resumen":"2 propuestas registradas","paso":2,"ts":1767225600000}
```

- `id:` de la trama: entero monotónico por tienda (no es el `id` del payload). Sirve para reanudar.
- `event:` uno de `ejecucion.inicio`, `ejecucion.paso`, `ejecucion.fin`.
- `data:` JSON con el payload `PayloadEjecucion`.

## Payload

| Campo | Tipo | Notas |
|---|---|---|
| `id` | string | Id de la ejecución (un mensaje procesado). Común a todos sus eventos. |
| `tienda` | string | Id público de la tienda (`acceso.id_publico`). Nunca el teléfono. |
| `agente` | `percepcion` \| `orquestador` \| `validador` \| `persistencia` | Agente al que se refiere el evento. |
| `modelo` | string \| null | `null` si el agente es determinista. |
| `ms` | entero >= 0 | Duración acumulada del agente en ese evento. |
| `tokens` | `{entrada, salida}` \| null | Enteros >= 0; `null` si no hubo llamada a un modelo. |
| `estado` | `en_curso` \| `ok` \| `omitido` \| `error` | |
| `resumen` | string (máx. 300) | Texto corto para mostrar en el panel. |
| `paso` | entero >= 0 | Orden del evento dentro de la ejecución. |
| `ts` | entero | Milisegundos desde epoch. |

Semántica por tipo de evento (por agente dentro de una ejecución):

- `ejecucion.inicio`: el agente empieza; `estado = en_curso`, `ms = 0`, `tokens = null`.
- `ejecucion.paso`: avance intermedio del agente (por ejemplo una llamada a herramienta).
- `ejecucion.fin`: el agente termina; `estado` es `ok`, `omitido` (por ejemplo percepción con mensaje de solo texto) o `error`, con `ms` y `tokens` finales.

## Endpoint (A5)

`GET /api/panel/eventos`

- Autenticación por cabecera `X-Panel-Token` (dueño, solo su tienda) o `X-Panel-Clave` (equipo, con `tienda` como query), con los mismos límites de fallos que `GET /api/panel`.
- Respuesta `text/event-stream`.
- Sin `Last-Event-ID`: al conectar reproduce las últimas 20 ejecuciones y luego sigue en vivo.
- Con `Last-Event-ID: n`: reanuda con los eventos de `id` mayor que `n`.
- Latido cada 15 s como comentario SSE (`: ping`).
