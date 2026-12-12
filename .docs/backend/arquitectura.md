# Arquitectura del backend

API FastAPI en `backend/app`. El frontend no se sirve desde este proceso. `main.py` es la raíz de composición: cabeceras, CORS, salud, simulador local, routers y el ciclo de vida del transporte MCP. La configuración sale solo de `config.py` (entorno y Secret Manager en Cloud Run). `shared/` tiene el reloj con zona configurable y no importa módulos.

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
