# Comandos de escritura del panel

`POST /api/panel/comandos`. Esquemas en `backend/openapi.json` (`ComandoAjustarStock`, `ComandoRegistrarAbono`). Implementación: `backend/panel_api.py` y `negocio.ejecutar_comando`, que delega en `negocio.aplicar_ops`.

## Petición

Unión discriminada por `tipo`; no se aceptan campos extra.

```json
{"tipo": "ajustar_stock", "datos": {"producto": "cafe", "stock": 12}, "idempotency_key": "ajuste-cafe-0001"}
{"tipo": "registrar_abono", "datos": {"cliente": "Carlos", "monto": 10.5}, "idempotency_key": "abono-carlos-0001"}
```

- `ajustar_stock`: `stock` entero estricto 0..10000. `producto` debe ser una clave existente del inventario.
- `registrar_abono`: `monto` > 0 y <= 1 000 000, redondeado a 2 decimales. `cliente` debe existir en `fiados`. Si el monto supera la deuda, el saldo queda en 0 y el cliente sale de `fiados` (igual que `aplicar_ops`); el movimiento guarda el monto indicado.
- `idempotency_key`: 8 a 64 caracteres `[A-Za-z0-9_-]`. La genera el cliente una vez por intención y la reutiliza en los reintentos.

## Autenticación

Igual que `GET /api/panel`: `X-Panel-Token` (dueño, solo su tienda; el query `tienda` se ignora) o `X-Panel-Clave` (equipo; `tienda` como query, y sin él se usa la tienda por defecto). Los fallos cuentan para el mismo límite por IP. La autenticación se evalúa antes que el cuerpo.

## Respuestas

| Código | Cuándo |
|---|---|
| 200 | Estado nuevo con la forma de `GET /api/panel` (`PanelTienda`). |
| 401 | Credenciales ausentes o inválidas, enlace revocado. |
| 404 | Tienda, producto o cliente inexistente. |
| 409 | La `idempotency_key` ya se aplicó. |
| 422 | Formato inválido. |
| 429 | Demasiados intentos fallidos. |

Los errores usan `{"detail": "..."}`, como el resto de la API.

## Idempotencia

- La comprobación de la clave y la aplicación ocurren en la misma transacción del almacén.
- Se guardan las últimas 100 claves en `claves_idempotencia` del estado de la tienda; ese campo no sale en ninguna respuesta. Una clave expulsada por antigüedad vuelve a ser aceptable.
- Un comando fallido (404, 422, 401) no consume la clave.
- Solo se guarda la clave, no el cuerpo: reutilizar una clave con otro cuerpo devuelve 409.
- Tras aplicar, se invalida la caché en memoria del panel de esa tienda en la instancia que procesó el comando.
