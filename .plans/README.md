# Planes de GemMype

Origen: `docs/actividades.md` (12 dic 2026).

| Plan | Actividad | Rama | Depende de | Estado |
|---|---|---|---|---|
| [A. Monolito modular + ADK + nube](arquitectura/monolito-modular-adk.md) | 2 | `feat/modular-monolith-adk` | — (bloqueante) | En progreso (A1–A3 en `main`; A4–A7 pendientes) |
| [B. Frontend React + Bun](frontend/migracion-react-bun.md) | 1 | `feat/react-frontend` | A2 (contrato API) | En progreso (B1 en `main`, B2 inconclusa en ronda 1; B3–B8 pendientes) |
| [C. Servidor MCP 2026-07-28](mcp/servidor-mcp-2026-07-28.md) | 3 | `feat/mcp-server` | A3 | C1–C3 y docs hechas en local; C4 (túnel) pendiente |

## Estado de las actividades (consolidación de worktrees en `main`)
- **Plan A (`feat/modular-monolith-adk` → `main`):** A1, A2 y A3 completadas y verificadas (`pytest`, `ruff`, `lint-imports`). Pendientes: A4 (ADK + Vertex AI), A5 (Cloud Tasks + SSE), A6 (despliegue GCP) y A7 (revisión final).
- **Plan B (`feat/react-frontend` → `main` en `frontend-next/`):** B1 completada; B2 con implementación base completa y ronda 1 iniciada (tonos `fiado`/`persistencia` y `--t-xs`), inconclusa en el resto de correcciones de dictamen/accesibilidad/capturas. Pendientes: cierre de B2 ronda 1 y fases B3–B8.
- **Plan C (`feat/mcp-server`):** C1–C3 implementadas sobre A3, sin esperar a A4 (el constructor es un puerto Gemini). Docs en `.docs/mcp/`. Pendiente: C4 (Cloudflare Tunnel, Inspector y Claude) y el registro en Engram.

## Orden de ejecución
1. **Plan A** hasta la fase A2. Esa fase fija el contrato API (OpenAPI, eventos SSE, comandos de escritura).
2. Desde ahí, **Plan B** puede correr en paralelo con el resto de A.
3. **Plan C** usa los servicios de `negocio` (A3). El constructor de funciones no bloquea en A4.
4. Cada plan se aprueba por separado antes de ejecutarlo. Los agentes trabajan en worktrees y no se hace push sin autorización.

## Decisiones confirmadas
- **Carpetas:** planes en `.plans/<propósito>/` y documentación nueva en `.docs/<área>/`. `docs/` se mantiene.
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
