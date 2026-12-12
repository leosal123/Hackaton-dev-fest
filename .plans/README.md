# Planes de GemMype

Origen: `docs/actividades.md` (12 dic 2026).

| Plan | Actividad | Rama | Depende de |
|---|---|---|---|
| [A. Monolito modular + ADK + nube](arquitectura/monolito-modular-adk.md) | 2 | `feat/modular-monolith-adk` | — (bloqueante) |
| [B. Frontend React + Bun](frontend/migracion-react-bun.md) | 1 | `feat/react-frontend` | A2 (contrato API) |
| [C. Servidor MCP 2026-07-28](mcp/servidor-mcp-2026-07-28.md) | 3 | `feat/mcp-server` | A3 y A4 |

## Orden de ejecución
1. **Plan A** hasta la fase A2. Esa fase fija el contrato API (OpenAPI, eventos SSE, comandos de escritura).
2. Desde ahí, **Plan B** puede correr en paralelo con el resto de A.
3. **Plan C** empieza cuando A3 y A4 están en `main`, porque usa los servicios de `negocio` y `agentes`.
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
