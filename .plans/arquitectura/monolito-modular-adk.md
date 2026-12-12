# Plan A: monolito modular, orquestación con Google ADK y backend listo para Google Cloud

- **Actividad:** 2 de `docs/actividades.md`
- **Rama:** `feat/modular-monolith-adk` (tarea nueva)
- **Estado:** en progreso (A1–A3 completadas en `main`; A4–A7 pendientes)

## Contexto
Hoy el backend tiene 6 módulos planos en `backend/`:
- `agente.py` hace **una sola** llamada a `generate_content` con function calling, usando una API key de AI Studio.
- `whatsapp.py` procesa el webhook de forma síncrona antes de responder.
- La traza (`negocio.log_traza`) guarda 8 entradas, pensadas para 4 pasos fijos.
- `main.py` sirve el frontend con `StaticFiles`.

Objetivos:
- Que la orquestación sea realmente multi-agente con modelos de Google.
- Que cada actividad de los modelos quede registrada para mostrarla en vivo.
- Separar el backend del frontend y desplegarlo como monolito modular que luego se pueda dividir rápido.

## Skills
- `api-and-interface-design`, `incremental-implementation`, `test-driven-development`
- `security-and-hardening`, `observability-and-instrumentation`
- `context7` para google-adk, Vertex AI, Cloud Tasks y pydantic-settings
- Revisión final: `code-review-and-quality`

## Métricas de éxito
1. Todos los escenarios actuales de `tests/test_webhook.py` y `tests/test_seguridad.py` pasan en pytest, sin perder ningún caso.
2. `lint-imports` (import-linter): 0 violaciones de fronteras entre módulos. `ruff check`: 0 errores.
3. `POST /webhook/whatsapp` responde 200 en menos de 300 ms en local, sin esperar a Gemini.
4. Cada mensaje genera 1 ejecución con pasos de `percepcion` (si hay media), `orquestador`, `validador` y `persistencia`, cada uno con agente, modelo, ms y tokens.
5. Ninguna operación se persiste sin pasar por `validador`. Hay un test que intenta saltárselo y falla.
6. El registro de agentes tiene un test de contrato: cada agente registrado tiene modelo, instrucciones y herramientas declaradas.
7. El pipeline de CD (Plan D, D4/D5) despliega la API desacoplada a Cloud Run (`southamerica-east1`), `/healthz`, `/readyz` y `/api/salud` responden `ok` y los logs estructurados no muestran errores con un mensaje real.

## Estructura destino
```
backend/
  pyproject.toml            dependencias + config de ruff, pytest e import-linter
  Dockerfile                solo la API
  app/
    main.py                 composition root: routers, lifespan, middlewares
    config.py               pydantic-settings, una sola fuente de las variables de entorno
    shared/                 errores, reloj/TZ, dependencias de auth y bus de eventos interno
    modules/
      negocio/
        domain/             aplicar_ops, reglas, plantillas por rubro
        application/        servicios públicos: registrar_operaciones, ajustar_stock, registrar_abono, kpis, resumen
        infrastructure/     RepoJson | RepoFirestore (puerto Repositorio)
      agentes/
        domain/             contratos (Propuesta, Ejecucion), registro de agentes
        application/        orquestar_mensaje(mensaje, contexto) -> ResultadoValidado
        infrastructure/     agentes ADK, herramientas (FunctionTool), callbacks de traza
      whatsapp/             webhook, cliente Graph, onboarding, comandos
      panel/                lectura + POST /api/panel/comandos
      acceso/               tokens HMAC (owner, panel; luego mcp)
      trazas/               ejecuciones/pasos + GET /api/panel/eventos (SSE)
      cola/                 puerto Cola: CloudTasksCola | InlineCola (local y tests)
  tests/                    pytest, un archivo por módulo + e2e del webhook
```
**Regla:** un módulo solo importa `modules.<x>.application` de otro módulo. `domain` no importa `infrastructure`. Se hace cumplir con contratos `layers` e `independence` de import-linter.

## Fases

### A1. Red de seguridad (completada)
- Pasar `backend/tests/test_webhook.py` y `test_seguridad.py` a pytest, con fixtures para el store temporal y la app, sin cambiar ningún escenario.
- Agregar `pyproject.toml` con ruff y pytest.
- **Commit:** `test: migrate backend tests to pytest`

### A2. Contrato API (completada)
- **OpenAPI:** dejar el actual tipado con modelos Pydantic de respuesta y exportarlo a `backend/openapi.json` con un script.
- **Eventos SSE:** `ejecucion.inicio`, `ejecucion.paso` y `ejecucion.fin`, documentados en `.docs/backend/eventos.md`. El payload incluye `id`, `tienda`, `agente`, `modelo`, `ms`, `tokens`, `estado` y `resumen`.
- **Comandos de escritura:** `POST /api/panel/comandos` con `{tipo: ajustar_stock|registrar_abono, datos, idempotency_key}`. Responde el estado nuevo o 409 si el comando está duplicado.
- **Commit:** `feat(api): define panel commands and trace events contract`

### A3. Reestructuración sin cambio de lógica (completada)
- Mover `negocio.py` → `modules/negocio`, `acceso.py` → `modules/acceso`, `panel_api.py` → `modules/panel` y `whatsapp.py` → `modules/whatsapp`.
- Agregar `config.py` (pydantic-settings) y los contratos de import-linter.
- Los tests de A1 deben seguir en verde en cada commit.
- **Commits:** uno por módulo movido, `refactor(<modulo>): move to modular layout`

### A4 y A5: pendientes, en paralelo, cada una en su worktree

**A4. Orquestación ADK + Vertex AI**
- Pipeline `SequentialAgent` "gemmype_pipeline":
  1. `percepcion`:
     - `LlmAgent` con `GEMINI_MODEL_PERCEPCION` (flash).
     - Transcribe el audio y describe imágenes y boletas.
     - Guarda su resultado en el estado con `output_key`.
     - **Se omite cuando el mensaje es solo texto**, para no hacer una llamada inútil.
  2. `orquestador`:
     - `LlmAgent` con `GEMINI_MODEL_ORQUESTADOR` (flash-lite).
     - Sus `FunctionTool` salen de las declaraciones actuales de `HERRAMIENTAS`.
     - Las tools **solo registran propuestas** en el estado y no persisten nada.
  3. `validador`:
     - `BaseAgent` determinista que reutiliza la lógica de `validar` (rangos, catálogo, límites).
- Registro de agentes en `agentes/domain/registro.py`, con su test de contrato.
- Callbacks `before/after_model` y `before/after_tool` que escriben pasos en `trazas` (ms y tokens tomados de `usage_metadata`).
- Vertex AI configurado con `GOOGLE_GENAI_USE_VERTEXAI=TRUE`, `GOOGLE_CLOUD_PROJECT` y `GOOGLE_CLOUD_LOCATION`, autenticado con la service account de Cloud Run.
- Sesión `InMemorySessionService` por request: el estado de negocio vive en Firestore.
- Tests con un modelo falso, sin red, para percepción, orquestación y validación.
- **Commits:** `feat(agentes): add ADK pipeline with perception, orchestrator and validator`, `feat(trazas): record agent steps via ADK callbacks`

**A5. Cola asíncrona + SSE**
- Webhook: valida la firma, deduplica por id de mensaje y encola con `Cola.encolar`. Responde 200.
- `POST /internal/tareas/procesar`: verifica el token OIDC de Cloud Tasks (audience = URL del servicio) y ejecuta el flujo actual de `procesar`.
- `InlineCola` para desarrollo local y tests, con el mismo comportamiento observable.
- `GET /api/panel/eventos`:
  - SSE autenticado con el token del panel, enviado en un header; el frontend lo consume con fetch streaming.
  - Lee `trazas` desde el repositorio, así funciona aunque haya varias instancias.
  - Heartbeat cada 15 s.
- **Commits:** `feat(cola): async webhook processing with Cloud Tasks`, `feat(trazas): stream execution events over SSE`

### A6. Corte API-only y configuración GCP (pendiente)
- `backend/Dockerfile` multi-stage con `uv` que empaqueta **solo la API**, con usuario no root (evolucionando el contenedor base de Plan D1).
- Eliminar `StaticFiles` de `main.py`, la bandera transitoria `SERVE_STATIC_FRONTEND` y la CSP de rutas `/panel`, que pasa al frontend (Plan B7).
- Verificar integración de la API con la infraestructura ya aprovisionada en `gdp-event-y37umq` (`southamerica-east1`): cola Cloud Tasks `gemmype-webhooks`, Firestore Native y service account `gemmype-api-sa` (`aiplatform.user`, `datastore.user`, `secretmanager.secretAccessor`, `cloudtasks.enqueuer`).
- `CORS_ORIGINS` con el dominio de Firebase Hosting.
- `.env.example` completo: agrega `GEMMYPE_STORE`, `GEMMYPE_DATA`, `TZ_OFFSET_HORAS`, las variables de Vertex y de Cloud Tasks, y `GEMINI_MODEL_*`.
- **Nota de alcance:** el pipeline automático de build, push a Artifact Registry, rollout `--no-traffic`, smoke test y rollback en Cloud Run se gestiona en **Plan D (`D4` y `D5`)** vía GitHub Actions + WIF (se reemplaza el `cloudbuild.yaml` manual).
- **Commit:** `chore(deploy): split API-only container and finalize GCP runtime config`

### A7. Code review y cierre (pendiente)
- Revisión con `code-review-and-quality` y `security-and-hardening`, verificando las 7 métricas una por una.
- Verificación funcional: levantar con `uvicorn app.main:app`, mandar un webhook firmado de prueba, revisar los logs y ver los eventos en `curl -N /api/panel/eventos`.
- Documentación en `.docs/backend/`: `arquitectura.md` (módulos y fronteras), `agentes.md` (pipeline ADK), `eventos.md` y `despliegue.md`.
- Registrar el cierre en Engram.

## Archivos afectados
- **Se mueven o se reemplazan:** `backend/{main,agente,negocio,panel_api,acceso,whatsapp}.py` → `backend/app/**`
- **Cambian:** `backend/seed_demo.py` (imports), `backend/requirements.txt` → `backend/pyproject.toml`, `backend/.env.example`, `Dockerfile` → `backend/Dockerfile`, `.dockerignore`, `README.md`
- **Nuevos:** `backend/openapi.json`, `backend/tests/**` (pipelines de CD en Plan D: `.github/workflows/*`, `infra/*`)

## Riesgos
- Puede que el nombre de modelo `gemini-3.5-*` no esté disponible en Vertex para la región. Los nombres van por variable de entorno y se verifican con context7 o la consola antes de A4.
- Cloud Tasks no garantiza el orden de las tareas. La consistencia la dan la transacción de Firestore y la deduplicación por id de mensaje.
