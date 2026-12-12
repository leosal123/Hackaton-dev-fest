# Planes de GemMype

Origen: `docs/actividades.md` (12 dic 2026).

| Plan | Actividad | Rama | Depende de | Estado |
|---|---|---|---|---|
| [A. Monolito modular + ADK + nube](arquitectura/monolito-modular-adk.md) | 2 | `feat/modular-monolith-adk` | — (bloqueante) | En progreso (A1–A6 en `main`; validacion GCP y A7 pendientes) |
| [B. Frontend React + Bun](frontend/migracion-react-bun.md) | 1 | `feat/react-frontend` | A2 (contrato API) | En progreso (B1 en `main`, B2 inconclusa en ronda 1; B3–B8 pendientes) |
| [C. Servidor MCP 2026-07-28](mcp/servidor-mcp-2026-07-28.md) | 3 | `fix/integracion-mcp-frontend` | A3 y A4 | C1–C4 en integración |
| [D. CI/CD y escalabilidad en GCP](devops/ci-cd-gcp.md) | CD GCP | `feat/cd-gcp-pipeline` | Infra `gdp-event-y37umq` (D5 depende de A6 y B7) | Pendiente de aprobación (D1–D6) |

## Estado de las actividades (consolidación de worktrees en `main`)
- **Plan A (`feat/modular-monolith-adk` → `main`):** A1, A2 y A3 completadas y verificadas (`pytest`, `ruff`, `lint-imports`). Pendientes: A4 (ADK + Vertex AI), A5 (Cloud Tasks + SSE), A6 (corte API-only para nube; el CD automático pasa a Plan D) y A7 (revisión final).
- **Plan B (`feat/react-frontend` → `main` en `frontend-next/`):** B1 completada; B2 con implementación base completa y ronda 1 iniciada (tonos `fiado`/`persistencia` y `--t-xs`), inconclusa en el resto de correcciones de dictamen/accesibilidad/capturas. Pendientes: cierre de B2 ronda 1 y fases B3–B8 (el CD de Firebase Hosting pasa a Plan D5).
- **Plan C (`feat/mcp-server`):** El PR #29 está en `main`. Los cambios adicionales de C1–C4 se integran desde `feat/mcp-c1-c4`.
- **Plan D (`feat/cd-gcp-pipeline`):** planificado, pendiente de aprobación. D1–D4 habilitan CI y CD automático en `main` hacia Cloud Run desde ya (Etapa 1); D5 desacopla Firebase Hosting + PR Previews cuando cierren A6 y B7 (Etapa 2).

## Orden de ejecución
1. **Plan A** hasta la fase A2. Esa fase fija el contrato API (OpenAPI, eventos SSE, comandos de escritura).
2. Desde ahí, **Plan B** y **Plan D (D1–D4, Etapa 1)** pueden correr en paralelo con el resto de A.
3. **Plan C** empieza cuando A3 y A4 están en `main`, porque usa los servicios de `negocio` y `agentes`.
4. **Plan D5 (Etapa 2)** se ejecuta cuando A6 y B7 cierran el desacoplamiento de API y frontend React.
5. Cada plan se aprueba por separado antes de ejecutarlo. Los agentes trabajan en worktrees y no se hace push sin autorización.

## Decisiones confirmadas
- **Carpetas:** planes en `.plans/<propósito>/` y documentación nueva en `.docs/<área>/`. `docs/` se mantiene.
- **CI/CD y GCP (`gdp-event-y37umq`, `southamerica-east1`):**
  - GitHub Actions + Workload Identity Federation (OIDC sin JSON keys) desplegando a Artifact Registry, Cloud Run y Firebase Hosting.
  - Estrategia incremental en 2 etapas: Etapa 1 activa CD en `main` de inmediato (Cloud Run con `frontend/` actual); Etapa 2 separa pipelines por rutas (`backend/**` → Cloud Run, frontend React → Firebase Hosting) tras A6/B7.
  - Rollout zero-downtime en `main`: revisión `--no-traffic` → `smoke-test.sh` → promoción 100 % (auto-preserva revisión anterior si falla) + rollback manual + Preview Channels en PRs.
- **Frontend:**
  - Bun + Vite (Rolldown) + React Compiler + Oxlint, en JS.
  - Panel y simulador en una sola app.
  - TanStack Query con caché persistida y escrituras optimistas.
  - Diseño con la skill `impeccable`.
- **Backend:**
  - Monolito modular.
  - Google ADK + Vertex AI.
  - 2 servicios: API en Cloud Run y frontend en Firebase Hosting.
  - Webhook asíncrono con Cloud Tasks y traza en vivo por SSE.
- **MCP:**
  - Spec 2026-07-28, Python SDK v2, stateless.
  - Lectura y escritura siempre validadas, más acciones rápidas.
  - Funciones a pedido como specs declarativas por tienda, solo de lectura, aprobadas por el owner.

## Inspiración (solo lectura, no modificar)
- `/home/diego/Documentos/trabajo/aws-unicorp-docs/lambda/jarvis-ws-message-fesos-prod/code/orquestador.py`: bucle con `MAX_ITER` y registro de agentes con test de contrato.
- `/home/diego/Documentos/trabajo/aws-unicorp-docs/proyectos/agencia-agentes/README.md`: adaptadores, riesgo decidido por código, aprobación del owner y bitácora de ejecuciones y pasos.
- `/home/diego/Documentos/trabajo/aws-unicorp-docs/lambda/LaiaResponse-fesos-whatsapp-api-prd.md`: pipeline por etapas, "el más nuevo gana" y respuestas por plantilla sin modelo.
