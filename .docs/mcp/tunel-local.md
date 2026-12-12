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

## Qué quedó verificado aquí

`backend/tests/test_mcp.py` cubre discover `2026-07-28`, el 401, el aislamiento entre tiendas, el rechazo de stock y de claves, la spec maliciosa y el ciclo propuesta → aprobación → invocación. No se ejecutaron `cloudflared`, MCP Inspector ni `claude mcp add` en esta máquina: sin ese túnel la métrica 7 del plan sigue pendiente.
