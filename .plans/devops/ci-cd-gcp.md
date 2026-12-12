# Plan D: despliegue continuo (CD) en Google Cloud y mejoras de eficiencia y escalabilidad

- **Actividad:** automatización CI/CD en Google Cloud (`gdp-event-y37umq`, `southamerica-east1`)
- **Rama:** `feat/cd-gcp-pipeline` (tarea nueva)
- **Depende de:** infraestructura base ya aprovisionada en `gdp-event-y37umq`; Etapa 2 depende de A6 (`#6`) y B7 (`#14`)
- **Estado:** pendiente de aprobación

## Contexto
La infraestructura base de GCP ya está creada en `gdp-event-y37umq` (`southamerica-east1`):
- Service account de runtime `gemmype-api-sa@gdp-event-y37umq.iam.gserviceaccount.com` (`datastore.user`, `secretmanager.secretAccessor`, `aiplatform.user`, `cloudtasks.enqueuer`).
- Firestore Native `(default)`, Artifact Registry `gemmype` (`southamerica-east1-docker.pkg.dev/gdp-event-y37umq/gemmype/api`) y cola Cloud Tasks `gemmype-webhooks`.

Limitaciones actuales en el repositorio que impiden un CD confiable y escalable:
- No existen workflows de CI ni CD en `.github/workflows/`: cualquier despliegue es manual.
- El `Dockerfile` raíz usa `pip install -r backend/requirements.txt` (en riesgo de drift frente a `backend/pyproject.toml` y `backend/uv.lock`) en una sola etapa sin caché reproducible.
- El backend expone solo `/api/salud` (sin separación liveness/readiness), carece de `lifespan` para apagado limpio en Cloud Run, usa logs en texto plano (`logging.basicConfig`) y recrea `Ajustes()` en cada llamada sin caché controlada.
- `main.py` acopla el servicio de `frontend/` legacy mediante `StaticFiles` sin bandera de transición para desacoplarlo sin romper el despliegue continuo.

## Mejoras arquitectónicas para eficiencia y escalabilidad
1. **Build reproducible y rápido (`uv` multi-stage):** migración de `Dockerfile` a multi-stage basado en `uv.lock` (`--frozen --no-dev`), eliminando el drift con `requirements.txt`, reduciendo el tamaño de imagen y acelerando el arranque en frío (cold start) en Cloud Run.
2. **Probes de ciclo de vida y observabilidad GCP:**
   - `GET /healthz` (liveness, cero I/O externo) y `GET /readyz` (readiness, valida configuración y conectividad Firestore en modo `firestore`), manteniendo `GET /api/salud` por compatibilidad.
   - `lifespan` en FastAPI para cierre ordenado ante `SIGTERM` en reciclado de revisiones de Cloud Run.
   - Logs estructurados en JSON (`severity`, `request_id`, `path`, `status`, `latency_ms`) alineados con Cloud Logging, sin exponer secretos ni PII.
   - Caché controlada de `Ajustes` (`lru_cache` con helper de limpieza para tests) y `CORS_ORIGINS` evaluado desde configuración sin acoplamiento rígido de import-time.
3. **Escalado declarativo y transición en 2 etapas sin downtime:**
   - Bandera `SERVE_STATIC_FRONTEND` (`1` en Etapa 1 para servir `frontend/` actual desde Cloud Run; `0` en Etapa 2 al mover el frontend a Firebase Hosting).
   - Configuración declarativa de escalado en Cloud Run (`--execution-environment gen2`, `--cpu-boost`, `--concurrency 80`, `--min-instances` parametrizable por variable para demo vs scale-to-zero, `--max-instances` como tope de costo).
   - En Etapa 2, despliegues independientes por `paths` filter: `backend/**` → Cloud Run y `frontend-next/**` (luego `frontend/**`) → Firebase Hosting.
4. **Seguridad zero-secret y rollout seguro:**
   - Autenticación exclusiva por Workload Identity Federation (OIDC, sin llaves JSON ni `FIREBASE_TOKEN`), restringida al repositorio `leosal123/Hackaton-dev-fest` y con una SA de despliegue (`gemmype-cd-sa`) separada de la SA de runtime (`gemmype-api-sa`).
   - Imágenes inmutables etiquetadas por `GITHUB_SHA`.
   - Rollout progresivo con `--no-traffic` → `smoke-test.sh` contra la URL etiquetada de la nueva revisión → promoción atómica al 100 % de tráfico. Si el smoke test falla, producción queda intacta en la revisión anterior.
   - Workflow de rollback manual en < 30 s sin reconstruir imagen.

## Skills
- `ci-cd-and-automation`, `security-and-hardening`, `observability-and-instrumentation`
- `performance-optimization`, `api-and-interface-design`, `test-driven-development`
- `context7` para `google-github-actions/auth`, `google-github-actions/deploy-cloudrun`, Firebase Hosting GitHub Actions, Cloud Run probes y `uv` en Docker
- Revisión final: `code-review-and-quality`

## Métricas de éxito
1. **Quality gates en CI:** `ruff check` (0 errores), `lint-imports` (0 violaciones), `pytest` (100 % en verde), chequeo de sincronía de `backend/openapi.json`, `oxlint` (0 warnings), `vitest` (100 % en verde) y `vite build` (< 150 KB JS inicial gzip) corren en paralelo en < 5 min.
2. **Contenedor eficiente:** imagen multi-stage con `uv.lock` (`--frozen --no-dev`), usuario no root, ≤ 250 MB y build incremental en CI < 90 s con caché Buildx.
3. **Probes y ciclo de vida:** `/healthz` responde `200` en < 50 ms sin I/O; `/readyz` valida configuración y Firestore (responde `503` si falla); `/api/salud` conserva contrato actual; `SIGTERM` cierra limpio sin errores en logs.
4. **Cero secretos estáticos en CI/CD:** 0 claves JSON de GCP ni `FIREBASE_TOKEN` en el repo o GitHub Secrets; 100 % Workload Identity Federation acotado a `leosal123/Hackaton-dev-fest`.
5. **CD automático zero-downtime en `main`:** cada push a `main` construye imagen con tag `GITHUB_SHA`, despliega revisión con `--no-traffic`, ejecuta `infra/scripts/smoke-test.sh` y solo promueve 100 % si pasa; ante fallo, 100 % del tráfico sigue en la revisión previa.
6. **Rollback verificable:** `.github/workflows/rollback.yml` revierte el 100 % del tráfico a la revisión anterior en < 30 s sin reconstruir imagen.
7. **Desacoplamiento independiente (Etapa 2):** cambios en frontend despliegan únicamente Firebase Hosting (con Preview Channel en cada PR) y cambios en backend despliegan únicamente Cloud Run.
8. **Seguridad y control de costos:** escaneo de vulnerabilidades en CI (0 hallazgos HIGH/CRITICAL sin mitigación), política de retención en Artifact Registry activa y tope `max-instances` configurado en Cloud Run.

## Arquitectura de pipelines

```
Pull Request ──▶ ci.yml (paralelo por paths: backend, frontend, docker-check, security)
                     └── (Etapa 2) cd-frontend.yml ──▶ Firebase Hosting Preview Channel

Push a main  ──▶ ci.yml (quality gates obligatorios)
                     ├── paths backend/** | Dockerfile | infra/** (y frontend/** en Etapa 1)
                     │     └── cd-backend.yml ──▶ WIF OIDC ──▶ Buildx push (:sha)
                     │                                           ──▶ Cloud Run (--no-traffic, tag sha-xxxx)
                     │                                           ──▶ smoke-test.sh
                     │                                           ──▶ update-traffic 100% (o mantiene previa)
                     └── (Etapa 2) paths frontend-next/** (luego frontend/**)
                           └── cd-frontend.yml ──▶ WIF OIDC ──▶ bun build (VITE_API_BASE_URL)
                                                             ──▶ Firebase Hosting live + smoke test

Manual       ──▶ rollback.yml (workflow_dispatch) ──▶ Cloud Run update-traffic a revisión previa
```

## Estructura destino
```
.github/
  workflows/
    ci.yml                       gates paralelos backend, frontend, docker y seguridad
    cd-backend.yml               CD automático a Cloud Run en main con --no-traffic + smoke test
    cd-frontend.yml              (Etapa 2) Preview Channels en PR y live deploy a Firebase Hosting
    rollback.yml                 rollback instantáneo de tráfico en Cloud Run
  dependabot.yml                 actualizaciones semanales de pip/uv, npm/bun y github-actions
infra/
  gcp/
    setup-wif.sh                 script idempotente: SA gemmype-cd-sa, WIF pool/provider y cleanup policy
    cloudrun-env.example         plantilla de GitHub Variables y Secret Manager requeridos
  scripts/
    smoke-test.sh                verificación HTTP contra URL de revisión (--no-traffic) y headers de seguridad
backend/
  Dockerfile                     (Etapa 2 / alineado con A6) multi-stage uv solo API
Dockerfile                       (Etapa 1) multi-stage uv compatible con frontend legacy vía SERVE_STATIC_FRONTEND
.docs/devops/
  ci-cd.md                       arquitectura de workflows, variables y flujo de despliegue
  wif-y-permisos.md              matriz IAM de gemmype-cd-sa vs gemmype-api-sa y condición OIDC
  rollback-y-operacion.md        guía de rollback, monitoreo de revisiones y límites de costo
```

## Fases y dependencias

- **En paralelo desde el inicio (cada una en su worktree):** **D1**, **D2** y **D3** no tienen dependencias entre sí y pueden ejecutarse en paralelo.
- **Bloqueante para CD activo:** **D4** depende de **D1 + D2 + D3**.
- **Etapa 2 desacoplada:** **D5** depende de **D4**, **A6 (`#6`)** y **B7 (`#14`)**.
- **Cierre y auditoría:** **D6** revisa Etapa 1 al concluir **D4** y realiza el cierre definitivo tras **D5**.

### D1. Eficiencia runtime, contenedor `uv` y probes Cloud Run (bloqueante para D4; paralelo con D2 y D3)
- Migrar `Dockerfile` a multi-stage con `uv` + `backend/pyproject.toml` + `backend/uv.lock` (`--frozen --no-dev`), usuario no root, `UV_COMPILE_BYTECODE=1`, eliminando dependencia en `backend/requirements.txt` y endureciendo `.dockerignore`.
- Agregar en `backend/app/main.py`:
  - `GET /healthz` (liveness sin I/O) y `GET /readyz` (readiness validando config y ping ligero a Firestore cuando `GEMMYPE_STORE=firestore`, retornando `503` si no está listo). Mantener `GET /api/salud`.
  - `lifespan` FastAPI para inicialización y apagado limpio ante `SIGTERM`.
  - Middleware/logger estructurado en JSON compatible con Cloud Logging (`severity`, `request_id`, `method`, `path`, `status`, `latency_ms`), sin registrar cabeceras sensibles ni tokens.
  - Bandera `SERVE_STATIC_FRONTEND` en `backend/app/config.py` (default `"1"` en Etapa 1; `"0"` en Etapa 2) y caché controlada de `ajustes()` con helper de reset para tests.
- Tests en `backend/tests/test_salud_probes.py` cubriendo `/healthz`, `/readyz` (ok y 503 simulado), `SERVE_STATIC_FRONTEND=0/1` y formato de logs sin fuga de secretos.
- **Commits:** `perf(docker): switch to multi-stage uv build from uv.lock`, `feat(api): add liveness/readiness probes, lifespan and structured logging`

### D2. Fundación IAM y Workload Identity Federation en GCP (bloqueante para D4 y D5; paralelo con D1 y D3)
- Crear script idempotente `infra/gcp/setup-wif.sh` para el proyecto `gdp-event-y37umq`:
  - Habilitar `iamcredentials.googleapis.com` y `sts.googleapis.com`.
  - Crear SA dedicada `gemmype-cd-sa@gdp-event-y37umq.iam.gserviceaccount.com` con roles mínimos: `roles/run.admin`, `roles/artifactregistry.writer`, `roles/firebasehosting.admin` (Etapa 2) y `roles/iam.serviceAccountUser` **solo** sobre `gemmype-api-sa`.
  - Crear Workload Identity Pool (`github-pool`) y OIDC Provider (`github-provider`) con condición `assertion.repository == 'leosal123/Hackaton-dev-fest'`.
  - Configurar política de limpieza en Artifact Registry `gemmype` (conservar últimas 10 imágenes con tag y purgar sin tag > 7 días).
- Documentar en `infra/gcp/cloudrun-env.example` las GitHub Repository Variables (`GCP_PROJECT_ID`, `GCP_REGION`, `GCP_WIF_PROVIDER`, `GCP_CD_SA`, `ARTIFACT_REPO`, `CLOUD_RUN_SERVICE`, `CLOUD_RUN_MIN_INSTANCES`, `CLOUD_RUN_MAX_INSTANCES`, `FIREBASE_SITE_ID`) y validar existencia de secretos en Secret Manager (sin almacenar valores en Git).
- **Commit:** `chore(infra): add WIF IAM setup script and Artifact Registry retention policy`

### D3. Pipeline de CI con quality gates y seguridad (bloqueante para D4; paralelo con D1 y D2)
- Crear `.github/workflows/ci.yml` en `pull_request` (hacia `main`) y `push` (en `main`) con `concurrency` cancel-in-progress y `dorny/paths-filter`.
- Jobs en paralelo:
  - `backend-quality`: `astral-sh/setup-uv`, `uv sync --frozen`, `ruff check`, `lint-imports`, `pytest`, y verificación de que `backend/openapi.json` está sincronizado con `scripts/export_openapi.py`.
  - `frontend-quality`: `oven-sh/setup-bun`, `bun install --frozen-lockfile`, `bun run lint`, `bun run test`, `bun run build` y chequeo de tamaño gzip del bundle inicial (< 150 KB).
  - `docker-build-check`: `docker/setup-buildx-action` verificando build con caché GHA sin push.
  - `security-scan`: `pip-audit` / Trivy filesystem scan fallando en HIGH/CRITICAL.
- Crear `.github/dependabot.yml` para `github-actions`, `uv`/`pip` (`backend/`) y `npm` (`frontend-next/`).
- Definir configuración recomendada de Branch Protection en `main` (checks obligatorios, sin force-push).
- **Commit:** `ci: add parallel quality gates, OpenAPI drift check and security scan`

### D4. CD Etapa 1: despliegue continuo a Cloud Run en `main` + rollback (bloqueante para D5 y D6; depende de D1, D2, D3)
- Crear `infra/scripts/smoke-test.sh`: verifica `/healthz` (`200`), `/readyz` (`200`), `/api/salud` (`200` + `ok: true`), cabeceras de seguridad (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) y rechazo `401` sin credenciales en `/api/panel`.
- Crear `.github/workflows/cd-backend.yml`:
  - Disparo en `push` a `main` (con filtro de rutas `backend/**`, `Dockerfile`, `infra/**`, y `frontend/**` durante Etapa 1) y `workflow_dispatch`.
  - `concurrency: { group: cd-backend-production, cancel-in-progress: false }` y environment `production`.
  - Reutiliza `ci.yml` como gate previo obligatorio.
  - Autentica con `google-github-actions/auth@v2` (OIDC), construye y publica imagen inmutable `southamerica-east1-docker.pkg.dev/gdp-event-y37umq/gemmype/api:${GITHUB_SHA}` con Buildx cache.
  - Despliega nueva revisión en Cloud Run con `--no-traffic`, tag `sha-${SHORT_SHA}`, `--service-account gemmype-api-sa@...`, `--execution-environment gen2`, `--cpu-boost`, `--concurrency 80`, `--min-instances`, `--max-instances`, referencias de Secret Manager y probes `/healthz` + `/readyz`.
  - Ejecuta `infra/scripts/smoke-test.sh` contra la URL de la revisión etiquetada.
  - Promueve el 100 % del tráfico solo si el smoke test pasa; en caso contrario falla el job dejando producción intacta.
- Crear `.github/workflows/rollback.yml` (`workflow_dispatch` con input `revision` opcional o `previous`, validado vía `env` sin interpolación directa en shell) que cambia el tráfico al 100 % a la revisión objetivo y valida con `smoke-test.sh`.
- **Commit:** `ci(cd): add zero-downtime Cloud Run CD pipeline and rollback workflow`

### D5. CD Etapa 2: Firebase Hosting continuo, PR Previews y desacoplamiento (depende de D4, A6 `#6` y B7 `#14`)
- Crear `.github/workflows/cd-frontend.yml`:
  - En `pull_request` (cambios en frontend): build con Bun + despliegue a Firebase Hosting Preview Channel vía WIF OIDC y comentario automático en el PR con URL efímera (expira en 7 días).
  - En `push` a `main` (cambios en frontend): gate de `frontend-quality` + build inyectando `VITE_API_BASE_URL` apuntando directo a la URL de Cloud Run (para preservar SSE sin buffering) + despliegue al canal `live` de Firebase Hosting + smoke test de `200`, presencia de CSP y ausencia de `unsafe-inline` en `script-src`.
- Actualizar `.github/workflows/cd-backend.yml` al cerrarse A6 (`#6`) y B7 (`#14`):
  - Apuntar build a `backend/Dockerfile` (solo API), quitar `frontend/**` del path filter y fijar `SERVE_STATIC_FRONTEND=0` (hasta retirar `StaticFiles` en A6).
- **Commit:** `ci(cd): add Firebase Hosting CD with PR previews and decouple backend trigger`

### D6. Code review, verificación end-to-end y cierre (final; depende de D4 para Etapa 1 y D5 para cierre total)
- Revisión con `code-review-and-quality` y `security-and-hardening` comprobando una a una las 8 métricas de éxito (permisos OIDC mínimos, sin shell injection en workflows, sin secretos expuestos, imágenes inmutables).
- Verificación funcional end-to-end:
  - Validar pipeline de CI en PR de prueba.
  - Validar despliegue automático tras merge a `main` revisando logs en GitHub Actions y Cloud Logging (formato JSON), URL de revisión `--no-traffic`, ejecución de `smoke-test.sh` y tráfico 100 %.
  - Probar `rollback.yml` revirtiendo a la revisión anterior y volviendo a promover.
  - En Etapa 2, validar Preview Channel de PR y despliegue automático a Firebase Hosting live.
- Documentación en `.docs/devops/`: `ci-cd.md`, `wif-y-permisos.md` y `rollback-y-operacion.md`.
- Registrar el cierre y las URLs/decisiones finales en Engram.
- **Commit:** `docs(devops): add CI/CD, WIF permissions and rollback runbooks`

## Archivos afectados
- **Nuevos:**
  - `.github/workflows/ci.yml`
  - `.github/workflows/cd-backend.yml`
  - `.github/workflows/cd-frontend.yml`
  - `.github/workflows/rollback.yml`
  - `.github/dependabot.yml`
  - `infra/gcp/setup-wif.sh`
  - `infra/gcp/cloudrun-env.example`
  - `infra/scripts/smoke-test.sh`
  - `backend/tests/test_salud_probes.py`
  - `.docs/devops/{ci-cd,wif-y-permisos,rollback-y-operacion}.md`
- **Cambian:**
  - `Dockerfile`, `.dockerignore`
  - `backend/app/main.py`, `backend/app/config.py`, `backend/.env.example`
  - `.plans/README.md`, `.plans/arquitectura/monolito-modular-adk.md`, `.plans/frontend/migracion-react-bun.md`

## Riesgos y mitigaciones
- **Secretos pendientes en Secret Manager:** el despliegue inicial de Cloud Run requiere que existan las versiones en Secret Manager (`GEMINI_API_KEY`, Meta tokens, `PANEL_CLAVE`, `PANEL_SECRETO`). `setup-wif.sh` verificará su presencia antes del primer deploy para evitar fallos crípticos en rollout.
- **Estado en memoria entre múltiples instancias de Cloud Run:** los límites por minuto (`whatsapp._ventana`, `panel._fallos_ip`) y `_cache` del panel siguen en memoria por instancia; se mantiene documentado como límite de arquitectura para hackathon y el diseño con `concurrency=80` + `max-instances` acotado reduce la fragmentación mientras se evalúa moverlos a Firestore/Memorystore en producción.
- **Cold starts durante la demo:** `CLOUD_RUN_MIN_INSTANCES` queda como variable del repositorio (`0` por defecto para costo cero; `1` el día del evento con un simple cambio de variable y redeploy).
- **Límites de cuota de GitHub Actions / Artifact Registry:** path filters + `concurrency` en PRs + limpieza automática de Artifact Registry evitan consumo innecesario.
