# Comandos de escritura del panel

`POST /api/panel/comandos`. Esquemas en `backend/openapi.json` (`ComandoAjustarStock`, `ComandoRegistrarAbono`). Implementación: `backend/app/modules/panel/application.py` y `negocio.ejecutar_comando` (`backend/app/modules/negocio/application.py`), que delega en `negocio.aplicar_ops`.

## Petición

Unión discriminada por `tipo`; no se aceptan campos extra.

```json
{"tipo": "ajustar_stock", "datos": {"producto": "cafe", "stock": 12}, "idempotency_key": "ajuste-cafe-0001"}
{"tipo": "registrar_abono", "datos": {"cliente": "Carlos", "monto": 10.5}, "idempotency_key": "abono-carlos-0001"}
```

- `ajustar_stock`: `stock` entero estricto 0..10000. `producto` debe ser una clave existente del inventario.
- `producto` y `cliente` se comparan tal cual con las claves del inventario y de `fiados`: distinguen mayúsculas, tildes y espacios, sin recortar ni normalizar.
- `registrar_abono`: `monto` es un número JSON (entero o decimal; nunca string ni booleano), > 0 y <= 1 000 000, redondeado a 2 decimales. `cliente` debe existir en `fiados`. Si el monto supera la deuda, el saldo queda en 0 y el cliente sale de `fiados` (igual que `aplicar_ops`); el movimiento guarda el monto indicado.
- `idempotency_key`: 8 a 64 caracteres `[A-Za-z0-9_-]`. La genera el cliente una vez por intención y la reutiliza en los reintentos.

## Autenticación

Igual que `GET /api/panel`: `X-Panel-Token` (dueño, solo su tienda; el query `tienda` se ignora) o `X-Panel-Clave` (equipo; `tienda` como query, y sin él se usa la tienda por defecto). Los fallos cuentan para el mismo límite por IP. La autenticación se evalúa antes que la validación del cuerpo: sin credenciales siempre es 401, aunque el cuerpo tenga campos inválidos. Excepción: un JSON sintácticamente inválido (que no se puede leer) da 422 antes de autenticar.

## Respuestas

| Código | Cuándo |
|---|---|
| 200 | Estado nuevo con la forma de `GET /api/panel` (`PanelTienda`). |
| 401 | Credenciales ausentes o inválidas, enlace revocado. |
| 404 | Tienda, producto o cliente inexistente. |
| 409 | La `idempotency_key` ya se aplicó con el mismo cuerpo. |
| 422 | Formato inválido, JSON ilegible, o `idempotency_key` ya usada con otro cuerpo (error en `loc: ["body", "idempotency_key"]`, con el formato 422 estándar de FastAPI). Tampoco se aplica nada si el comando no tuvo efecto. |
| 429 | Demasiados intentos fallidos. |

Los errores usan `{"detail": "..."}`, como el resto de la API.

## Idempotencia

- La comprobación de la clave y la aplicación ocurren en la misma transacción del almacén.
- Se guardan las últimas 100 entradas `{clave, huella}` en `claves_idempotencia` del estado de la tienda; ese campo no sale en ninguna respuesta. La huella es el SHA-256 de la operación normalizada. Una clave expulsada por antigüedad vuelve a ser aceptable.
- Misma clave y mismo cuerpo: 409, sin aplicar nada; el cliente puede refrescar el estado sin revertir. Misma clave y otro cuerpo: 422, sin aplicar nada; el cliente debe revertir su cambio optimista.
- Un comando fallido (401, 404, 422) no consume la clave. Si `aplicar_ops` no produce ningún efecto, el comando falla antes de guardar la clave.
- Tras aplicar, se invalida la caché en memoria del panel de esa tienda en la instancia que procesó el comando.
