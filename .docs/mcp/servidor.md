# Servidor MCP de GemMype

Endpoint stateless de la spec **2026-07-28**, montado en `{PUBLIC_URL}/mcp`. El SDK es `mcp==2.3.0`. Cada token pertenece a una sola tienda.

## Conexión

El dueño escribe `mcp` por WhatsApp. Si `PUBLIC_URL` es `https://…` y el secreto de firma está configurado, el bot responde:

```text
URL: https://<host>/mcp
Authorization: Bearer <token>
```

El token dura 30 días. El chat del panel no guarda el bearer: el espejo dice «Token MCP enviado». `mcp nuevo` sube `mcp_gen` y deja inválidos los tokens anteriores. `panel nuevo` no los toca, y un token MCP no abre `/api/panel`.

El cliente envía `Authorization: Bearer`. Sin token, con firma inválida, con alcance distinto de `mcp`, o con generación distinta de `mcp_gen`, la respuesta es **401**. El verificador no lee Firestore hasta que el HMAC es válido.

`MCP_ALLOWED_HOSTS` y `MCP_ALLOWED_ORIGINS` se leen en cada request (un valor puede terminar en `:*`). Un host fuera de la lista responde **403**. Si el túnel cambia de hostname, hay que ponerlo en el entorno y volver a arrancar uvicorn. El orden está en [tunel-local.md](tunel-local.md).

Un `POST` a `/mcp` (sin barra final) se reescribe a `/mcp/` antes del montaje. La URL que se entrega al dueño es la que no lleva barra.

## Tools fijas

| Tool | Efecto |
|---|---|
| `ver_inventario` | Proyección del inventario de esta tienda. |
| `ver_kpis_hoy` | Ventas, gastos, margen y deuda de hoy. |
| `ver_fiados` | Fiados pendientes. |
| `ver_movimientos` | Últimos movimientos. |
| `resumen_del_dia` | El mismo resumen en texto. |
| `registrar_venta` | Venta al contado. `cantidad` entera. El stock debe alcanzar. |
| `registrar_gasto` | Gasto. |
| `registrar_abono` | Abono de un cliente que ya debe. No puede superar la deuda. |
| `ajustar_stock` | Conteo absoluto (`cantidad_contada`), no un delta. |
| `proponer_funcion` | Deja una función en estado `propuesta`. No queda usable. Ver [funciones-custom.md](funciones-custom.md). |

Las cuatro escrituras exigen `idempotency_key` de 8 a 64 caracteres `[A-Za-z0-9_-]`. Pasan por `validar` y por `negocio.ejecutar_comando` dentro de la misma transacción, con `origen="mcp"`. Si `validar` descarta la operación, el producto no existe, la cantidad supera el stock o el abono supera la deuda, no se escribe nada. WhatsApp sigue avisando y recortando el stock a 0; MCP rechaza.

La misma clave con el mismo cuerpo no se aplica dos veces. La misma clave con otro cuerpo se rechaza. La ventana es la de la tienda: las últimas 100 claves, compartida con el panel. Una clave expulsada por antigüedad puede volver a aplicarse.

## Resources y prompts

Resources, todos `application/json` y de la tienda del token:

- `tienda://inventario`
- `tienda://fiados`
- `tienda://kpis/hoy`

Prompts: `cierre_de_caja`, `reponer_stock`, `cobrar_fiados`. Llevan los números como datos y piden al modelo que no invente cifras.

Las listas usan cache hint `private`. `tools/list` utiliza `ttl_ms=0` para consultar siempre las herramientas vigentes de cada tienda. No hay caché de proceso por URI: la misma `tienda://inventario` no se comparte entre tiendas. Las tools `custom_*` se arman en cada request.

## Protección de recursos

- El cuerpo de una petición MCP no puede superar 1 MiB, incluso si llega fragmentado.
- Una tienda reserva su cupo diario antes de llamar a Gemini. Solo las primeras 10 propuestas del día alcanzan el modelo; un fallo, una spec inválida o un timeout devuelve el cupo.
- El constructor tiene un timeout de 15 segundos.
- Una función custom rechaza una fuente de más de 500 filas antes de copiarla y comprueba el límite de 1 segundo entre pasos.
- El almacén JSON usa un archivo temporal único por proceso e hilo y reintenta reemplazos bloqueados de forma transitoria por Windows.

## Límites conocidos

- El prototipo usa un bearer por tienda, no OAuth 2.1.
- `server/discover` anuncia `2026-07-28` y `serverInfo` GemMype. El cliente en memoria del SDK no pasa por el HTTP, así que el 401 se prueba contra la app montada.
- Las funciones custom aparecen en `tools/list` tras la aprobación del dueño. El procedimiento de validación externa está en [tunel-local.md](tunel-local.md).


## Integración con los planes A4, A5 y A6

- Google ADK: 2.10.0.
- MCP SDK: 2.3.0.
- Dependencias reproducibles mediante uv.lock.
- El transporte HTTP se crea por ciclo de vida de FastAPI.
- El constructor utiliza Vertex AI cuando
  GOOGLE_GENAI_USE_VERTEXAI está habilitado.
- Google AI Studio permanece disponible para desarrollo local.
- PUBLIC_URL identifica el backend y el endpoint MCP.
- PANEL_PUBLIC_URL identifica el frontend React.
- La validación real de Vertex AI y del cliente MCP externo
  requiere infraestructura y credenciales autorizadas.

SequentialAgent permanece disponible en ADK 2.10.0,
aunque está deprecado. Su migración se evaluará por separado.
