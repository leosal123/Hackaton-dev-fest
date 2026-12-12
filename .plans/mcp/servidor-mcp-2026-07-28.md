# Plan C: servidor MCP (spec 2026-07-28) con funciones declarativas por tienda

- **Actividad:** 3 de `docs/actividades.md`
- **Rama:** `feat/mcp-c1-c4`
- **Depende de:** Plan A, fase A3 (módulos `negocio`/`acceso`). El constructor no espera a A4: es un puerto (`usar_constructor`, por defecto Gemini).
- **Estado:** C1–C4 hechas en `feat/mcp-c1-c4`. C5 revisada contra las 7 métricas; la documentación está en `.docs/mcp/`. Engram no está en este entorno, así que el cierre queda en este plan y no en ese registro.

## Contexto
El objetivo es que el dueño de la tienda (o un cliente MCP como Claude o Gemini CLI) pueda consultar y operar su negocio. También que pueda pedir funciones nuevas a medida sin que esas funciones afecten al sistema.

La versión "MCP 2.0" corresponde a la spec **2026-07-28**:
- Núcleo stateless: sin `initialize` ni `Mcp-Session-Id`.
- `server/discover`.
- Headers `Mcp-Method` y `Mcp-Name`.
- Listas con cache hints.
- Multi Round-Trip Requests.
- Framework de extensiones.

Se implementa con el **Python SDK v2** (`MCPServer`).

## Skills
- `source-driven-development` + `context7` (`/modelcontextprotocol/python-sdk`, spec `2026-07-28`): `MCPServer`, `streamable_http_app`, `TransportSecuritySettings`, `TokenVerifier`/`AuthSettings`, resources, prompts y cache hints.
- `security-and-hardening`, `api-and-interface-design`, `test-driven-development`.
- Revisión final: `code-review-and-quality`.

## Métricas de éxito
1. `server/discover` responde `supportedVersions` con `2026-07-28` y `serverInfo` en `_meta`.
2. Token ausente, inválido o revocado → 401. Una tienda no puede leer ni escribir datos de otra (test de aislamiento).
3. El 100 % de las escrituras pasa por los servicios de `negocio` y por `validar`. Un test con argumentos fuera de rango o productos inexistentes confirma que se rechazan.
4. Escrituras idempotentes: la misma `idempotency_key` no aplica dos veces.
5. Specs de funciones custom:
   - Se rechaza toda primitiva desconocida, toda escritura y todo límite excedido (pasos, filas, tiempo).
   - Una función en estado `propuesta` no aparece en `tools/list`.
   - Una función `activa` solo aparece para el token de su tienda.
6. `lint-imports`: `mcp.funciones` no puede importar servicios de escritura.
7. Funciona de punta a punta por Cloudflare Tunnel desde MCP Inspector y desde `claude mcp add --transport http`, sin errores en los logs.

## Diseño

### Módulo
```
backend/app/modules/mcp/
  servidor.py        MCPServer("GemMype"), registro de tools, resources y prompts; montaje en /mcp
  auth.py            TokenVerifier sobre acceso (scope "mcp", generación mcp_gen revocable)
  tools_lectura.py   ver_inventario, ver_kpis_hoy, ver_fiados, ver_movimientos, resumen_del_dia
  tools_escritura.py registrar_venta, registrar_gasto, registrar_abono, ajustar_stock (idempotency_key)
  prompts.py         acciones rápidas: cierre_de_caja, reponer_stock, cobrar_fiados
  funciones/
    spec.py          JSON Schema de la spec declarativa + validación
    primitivas.py    filtrar, ordenar, agrupar, sumar, contar, top_n, proyectar (puras, solo lectura)
    interprete.py    ejecuta el plan con límites (≤ 10 pasos, ≤ 500 filas, ≤ 1 s)
    constructor.py   agente ADK "constructor": convierte el pedido en una spec (vía agentes.application)
    repositorio.py   negocios/{n}/funciones/{id}: propuesta | activa | archivada
```

### Montaje
- `app.mount("/mcp", mcp.streamable_http_app(json_response=True, transport_security=...))`.
- El lifespan del host entra a `mcp.session_manager.run()`.
- `allowed_hosts` y `allowed_origins` vienen de la variable de entorno `MCP_ALLOWED_HOSTS` (hostname del túnel o de Cloud Run).

### Auth
- El token se pide por WhatsApp con el comando `mcp`, que responde con el token y las instrucciones de conexión.
- `mcp nuevo` revoca los tokens anteriores (incrementa `mcp_gen`).
- Se envía como `Authorization: Bearer`.

### Funciones a pedido
1. Un cliente llama a `proponer_funcion(descripcion)`. El agente constructor genera la spec: `{nombre, descripcion, input_schema, plan:[{primitiva, args}]}`. Las fuentes posibles son `inventario`, `movimientos` y `fiados`.
2. Se valida la spec. Si es válida, se guarda como `propuesta` y se avisa al owner por WhatsApp con botones Aprobar/Rechazar. También se puede aprobar desde el panel, que es la ruta de B4.
3. Al aprobarla pasa a `activa`. Aparece en `tools/list` de esa tienda como `custom_<slug>`, y la lista cambia su cache hint.
4. Al invocarla, `interprete` la ejecuta sobre un snapshot de solo lectura de la tienda. Nunca ejecuta código generado.

## Fases

### C1. Servidor base y auth (hecha en local)
- Agregar la dependencia `mcp` v2 y montar `/mcp`.
- `TokenVerifier`, comando `mcp` y `mcp nuevo` en WhatsApp.
- Tests con el cliente del SDK en memoria: discover, 401 y aislamiento.
- **Commit:** `feat(mcp): mount stateless MCP server with per-store auth`

### C2 y C3: hechas en el mismo árbol (comparten `servidor.py`, WhatsApp y `pyproject.toml`)

**C2. Tools, resources y prompts**
- Lectura y escritura sobre `negocio.application`, con escrituras validadas e idempotentes.
- Resources `tienda://inventario`, `tienda://fiados` y `tienda://kpis/hoy`.
- Prompts de acciones rápidas.
- **Commit:** `feat(mcp): add read/write tools, resources and quick-action prompts`

**C3. Funciones declarativas**
- Spec, primitivas, intérprete con límites, constructor ADK, repositorio y flujo de aprobación.
- Contrato de import-linter que aísla `mcp.funciones`.
- Tests de spec maliciosa: primitiva desconocida, intento de escritura, bucle o límites excedidos, otra tienda.
- **Commit:** `feat(mcp): add owner-approved declarative custom functions`

### C4. Prueba local con Cloudflare Tunnel (hecha el 12 dic 2026)
1. Correr `uvicorn app.main:app --port 8080`.
2. Abrir el túnel con `cloudflared tunnel --url http://localhost:8080` y poner el hostname `*.trycloudflare.com` en `MCP_ALLOWED_HOSTS`.
3. Conectar con MCP Inspector y con `claude mcp add --transport http gemmype https://<host>/mcp --header "Authorization: Bearer <token>"`.
4. Ejercitar todas las tools, un resource, un prompt y el ciclo proponer → aprobar → invocar de una función custom.
5. Revisar los logs.

### C5. Code review y cierre (revisión hecha; sin Engram)
- Métricas 1 a 6: `tests/test_mcp.py` y el contrato de import-linter. La 7 quedó en el túnel: Inspector CLI y `claude mcp add` conectaron. Sin `GEMINI_API_KEY`, `proponer_funcion` no guarda una spec.
- La descripción del pedido no se ejecuta. El constructor la trata como dato y `validar_spec` rechaza primitivas fuera de la lista. El aviso de aprobación muestra el texto completo y los pasos, no un recorte de 200 caracteres.
- Solo se proyecta la fuente elegida y se rechaza antes de copiarla si supera 500 filas. El tope de tiempo se comprueba antes de cada paso y después del último.
- Una tienda no elige el número de otra: las tools usan el sujeto del token. El caché de las listas es `private`.
- El cupo se reserva dentro de la transacción y se devuelve al día correcto si hay error de construcción, validación o cancelación antes de guardar. El modelo tiene timeout, el fallo de aviso no pierde la propuesta guardada y el endpoint limita cuerpos a 1 MiB.
- La carga por túnel completó 200/200 lecturas con concurrencia 20. La idempotencia concurrente pasó 25 repeticiones. `pip-audit` no encontró vulnerabilidades conocidas y Bandit no dejó hallazgos.
- El cierre en Windows volvió a pasar por Cloudflare Tunnel con Gemini, MCP Inspector y Claude Code. Incluyó carga local y por HTTPS, reapertura del servicio y persistencia de la función aprobada. Los resultados y el alcance están en [la prueba del túnel](../../.docs/mcp/tunel-local.md#cierre-c1c5-en-windows).
- Documentación en `.docs/mcp/`: `servidor.md`, `funciones-custom.md` y `tunel-local.md`.
- Engram no está disponible aquí. El cierre queda escrito en este plan.

## Archivos afectados
- **Nuevos:** `backend/app/modules/mcp/**`, `backend/tests/test_mcp*.py`
- **Cambian:**
  - `backend/app/main.py` (montaje y lifespan)
  - `backend/app/modules/acceso` (scope mcp)
  - `backend/app/modules/whatsapp` (comandos `mcp`, aprobación de funciones)
  - `backend/pyproject.toml`
  - `backend/.env.example` (`MCP_ALLOWED_HOSTS`)

## Decisiones y límites conocidos
- **Auth:** se usa un bearer por tienda en lugar de OAuth 2.1 con CIMD. Basta para el prototipo, pero la spec recomienda OAuth para servidores remotos y queda como mejora futura.
- **Funciones custom:** en v1 son solo de lectura. Las escrituras siguen disponibles únicamente con las tools fijas y validadas.
