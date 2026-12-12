# Arquitectura del backend

API FastAPI en `backend/app`. El frontend no se sirve desde este proceso. `main.py` es la raíz de composición: cabeceras, CORS, salud, simulador local, routers y el ciclo de vida del transporte MCP. La configuración sale solo de `config.py` (entorno y Secret Manager en Cloud Run). `shared/` tiene el reloj con zona configurable y no importa módulos.

En local se usan un almacén JSON y una cola inline. La configuración de nube selecciona Firestore, Cloud Tasks y Vertex AI.

## Módulos

| Módulo | Responsabilidad | No hace |
|---|---|---|
| `negocio` | Reglas comerciales, comandos e idempotencia. Puerto `Repositorio`: archivo local o Firestore. | Llamar a Gemini, Meta o Cloud Tasks. |
| `acceso` | Tokens HMAC del panel y de MCP, id público de tienda e id de ejecución. | Elegir qué tienda puede ver una petición. |
| `agentes` | Pipeline ADK. Las herramientas solo proponen. El validador es quien deja salir operaciones. | Persistir ventas ni hablar con WhatsApp. |
| `trazas` | Eventos de ejecución y el generador SSE. | Autenticar al panel. |
| `cola` | Puerto `Cola`: inline en local o Cloud Tasks. Verificación OIDC del trabajador. | Aplicar reglas de negocio. |
| `whatsapp` | Webhook de Meta, onboarding, comandos y envío por Graph. | Confiar en un POST sin firma. |
| `panel` | Lectura, comandos y SSE del tablero. | Fabricar tokens. |
| `mcp` | Servidor MCP de la tienda, con herramientas de lectura y de escritura aprobadas. | Importar el almacén desde `mcp.funciones`. |

El detalle del pipeline está en `agentes.md`. Los eventos, en `eventos.md`. La cola, en `cola.md`. Los comandos, en `comandos.md`. El despliegue, en `despliegue.md`.

## Fronteras de importación

`import-linter` las exige en `backend/pyproject.toml`.

- Dentro de cada módulo el orden es `application`, luego `infrastructure`, luego `domain`. `domain` no importa `infrastructure`.
- Un módulo solo usa la capa `application` de otro. No entra a su `domain` ni a su `infrastructure`.
- No hay ciclos. El orden permitido es `main`, después `whatsapp` o `panel`, después `mcp`, `agentes`, `trazas`, `negocio` o `acceso`, y al final `cola`.
- `config` y `shared` no dependen de los módulos ni de `main`. Los módulos no importan `main`.
- `mcp.funciones` no importa negocio, agentes, WhatsApp, panel, acceso, trazas, cola ni `main`.

## Fronteras de confianza

Entran datos no confiables por el webhook de Meta, el panel, el simulador, el trabajador interno y las respuestas del modelo.

- `POST /webhook/whatsapp` exige HMAC-SHA256 (`X-Hub-Signature-256`) sobre el cuerpo crudo, con `META_APP_SECRET`. Sin secreto o con firma inválida responde 403. El cuerpo tiene tope de tamaño.
- El alta de tiendas es lista cerrada, o registro abierto con tope si `REGISTRO_ABIERTO=1`. Hay límite en memoria por número y cuota diaria por tienda.
- La descarga de medios solo acepta HTTPS en hosts de Meta, con tipos y tamaño acotados, y sin seguir redirecciones.
- El panel autentica con `X-Panel-Token` (dueño, HMAC, vencimiento y generación) o `X-Panel-Clave` (equipo). El dueño solo ve su tienda. El teléfono no sale en claro. Los fallos cuentan para un límite por IP; un acierto no se bloquea. En Cloud Run la IP es el último valor de `X-Forwarded-For`.
- `POST /internal/tareas/procesar` solo existe con `GEMMYPE_COLA=cloudtasks`. Exige un ID token de Google cuya audiencia es la URL HTTPS del servicio, el emisor es Google, el email es la cuenta configurada y `email_verified` es verdadero. No usa las cabeceras `X-CloudTasks-*` como identidad. En modo inline el endpoint responde 404.
- `POST /api/mensaje` responde 404 salvo `ENABLE_DEMO_API=1`.
- Los secretos (`GEMINI_API_KEY`, tokens de Meta, `META_APP_SECRET`, `PANEL_CLAVE`, `PANEL_SECRETO`) son `SecretStr`. No van en el repositorio. `.env.example` solo tiene placeholders.

La deduplicación por id de mensaje y la transacción del almacén están descritas en `cola.md`. Cloud Tasks puede reentregar y no conserva el orden; la consistencia queda en esa deduplicación y en la transacción.

## Flujos de integración

- WhatsApp entrega un webhook firmado. La API valida la firma y encola el mensaje. El trabajador obtiene el contexto de la tienda, ejecuta ADK, aplica las reglas y guarda el resultado. Para Cloud Tasks, el trabajador también verifica OIDC.
- Una sesión de panel consulta `/api/panel` y puede escribir por `/api/panel/comandos`. La API también expone `/api/panel/eventos`. El frontend actual refresca el panel mediante polling.
- Un cliente MCP autorizado opera sobre la misma tienda y el mismo almacén. Una escritura MCP es visible en la siguiente actualización del panel. Los tokens de MCP y de panel tienen alcances independientes.

## Evidencia local

Validación con almacén temporal, Uvicorn local y servicios externos simulados.

| Métrica del Plan A | Resultado |
|---|---|
| 1. Regresión del webhook y seguridad | Suite de backend verde. Incluye firmas de Meta, autorización y aislamiento por tienda. |
| 2. Fronteras y lint | Ruff verde y 13 contratos de Import Linter respetados. |
| 3. ACK antes del modelo | El webhook firmado respondió 200 en 2,4 ms con 400 ms de retraso simulado en la consulta. |
| 4. Trazas de ejecución | `curl -N` recibió inicio, paso de persistencia y fin. Las pruebas ADK cubren percepción, orquestación, validación y metadatos. |
| 5. Validación obligatoria | La prueba de omisión del validador falla de forma controlada y la prueba de webhook confirma que una propuesta descartada no se persiste. |
| 6. Registro de agentes | `test_registro_de_agentes` comprueba el contrato. |
| 7. CD y ejecución real | Probes, logs estructurados y CD de Cloud Run siguen en el Plan D. `/api/salud` responde 200 en Cloud Run. |
