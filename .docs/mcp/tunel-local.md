# Prueba local con Cloudflare Tunnel

El hostname de `*.trycloudflare.com` cambia en cada túnel. Hay que conocerlo antes de arrancar la API, porque `MCP_ALLOWED_HOSTS` se lee al crear el proceso.

## Orden

1. Deja el puerto 8080 libre.
2. Abre el túnel primero:

```text
cloudflared tunnel --url http://localhost:8080
```

3. Copia el hostname que imprime (sin `https://`) y el origen completo. En `.env`:

```text
PUBLIC_URL=https://<hostname>
MCP_ALLOWED_HOSTS=localhost:*,127.0.0.1:*,<hostname>
MCP_ALLOWED_ORIGINS=http://localhost:*,http://127.0.0.1:*,https://<hostname>
```

4. Arranca la API después de guardar el entorno:

```text
uvicorn app.main:app --port 8080
```

Si se arranca uvicorn antes de anotar el hostname, el `POST` al túnel responde 403 hasta reiniciar el proceso con la lista nueva.

## Cliente

Por WhatsApp, en el número de la tienda: `mcp`. La respuesta trae la URL `https://<hostname>/mcp` y el bearer. En el chat del panel el token no aparece.

MCP Inspector y Claude usan esa URL y la cabecera:

```text
claude mcp add --transport http gemmype https://<hostname>/mcp --header "Authorization: Bearer <token>"
```

Qué ejercitar: las tools de lectura y de escritura, un resource, un prompt, y el ciclo `proponer_funcion` → botón Aprobar → invocar `custom_<slug>`. `mcp nuevo` debe dejar el bearer anterior en 401.

## Qué quedó verificado el 12 dic 2026

`cloudflared` 2026.12.0 abrió un túnel rápido hacia `uvicorn` en el puerto 8080. El cliente del SDK, por HTTPS, comprobó:

- sin token, `POST /mcp` responde 401;
- `server/discover` anuncia `2026-07-28` y `serverInfo` GemMype;
- las diez tools fijas, el resource `tienda://kpis/hoy` y el prompt `cierre_de_caja`;
- una tienda ve su inventario y no el de la otra;
- una venta se aplica una vez y la misma `idempotency_key` se rechaza;
- tras aprobar `custom_cafes_bajos`, la tool aparece solo para esa tienda y la otra recibe error.

`claude mcp add --transport http` quedó conectado a ese túnel. El CLI de MCP Inspector, con `--protocol-era modern`, listó las tools, ejecutó `custom_cafes_bajos` y leyó `tienda://inventario`. En esa primera ejecución, `GEMINI_API_KEY` estaba vacío y la aprobación se ejercitó mediante `resolver_aprobacion`, el mismo servicio que el botón de WhatsApp. El hostname `*.trycloudflare.com` deja de servir cuando se cierra `cloudflared`.

## Revalidación de C5

Con una clave Gemini operativa, `proponer_funcion` generó una spec válida, el owner la aprobó y MCP Inspector invocó la tool resultante por HTTPS. GemMype también respondió una consulta real y rechazó un mensaje que intentaba registrar un producto inexistente y revelar la clave.

La carga de lectura hizo 200 llamadas a `ver_inventario`, con concurrencia 20 sobre 10 conexiones: 200 correctas, 0 errores, 30.56 solicitudes/s y p99 de 1278.04 ms en el túnel rápido. La prueba de idempotencia concurrente pasó 25 ejecuciones consecutivas.

La revalidación local hizo 500 llamadas con concurrencia 50 sobre 20 conexiones: 500 correctas, 0 errores, 31.2 solicitudes/s y p99 de 2571.99 ms. La suite completa pasó 241 pruebas; Ruff, los 12 contratos de imports y Bandit quedaron sin hallazgos, y `pip-audit` no encontró vulnerabilidades conocidas en `requirements.txt`.

## Cierre C1–C5 en Windows

En una instancia aislada con dos tiendas sintéticas y repositorio JSON, se probaron por HTTPS las diez herramientas fijas, los tres recursos, los tres prompts, la revocación y el aislamiento entre tiendas. Gemini generó una propuesta, que se aprobó mediante el webhook firmado y se ejecutó en MCP Inspector; Claude Code reportó `Connected`. Se simuló la entrega saliente de WhatsApp, no el webhook de aprobación.

Durante la carga simultánea, el túnel completó 200/200 lecturas con concurrencia 20 (p99: 6,43 s) y el acceso local 500/500 con concurrencia 50 (p99: 7,72 s). También se hicieron 25 carreras de ocho peticiones con la misma clave: en cada carrera se registró un único gasto. Estas cifras corresponden a carga concurrente en el entorno de pruebas, no a un objetivo de latencia de producción.

Tras reiniciar Uvicorn, el mismo túnel volvió a servir `/api/salud` y la función aprobada seguía listada. No se registraron errores de aplicación durante la prueba. Pasaron 253 pruebas de backend y 35 de frontend, los 12 contratos de imports, Ruff, Oxlint y `vite build`. `uv sync --locked` fue reproducible; Bandit no reportó hallazgos en MCP y `pip-audit` no encontró vulnerabilidades conocidas en las dependencias de ejecución auditadas. No se probaron Firestore ni la entrega real de Meta.
