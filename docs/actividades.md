# Nuevas ideas

Planes: [.plans/README.md](../.plans/README.md). Actividad 1 → [Plan B](../.plans/frontend/migracion-react-bun.md), actividad 2 → [Plan A](../.plans/arquitectura/monolito-modular-adk.md), actividad 3 → [Plan C](../.plans/mcp/servidor-mcp-2026-07-28.md).

- [ ] Pasar frontend a react: iniciar un proyecto de react con bun en js con motor de Oxlint y motor de renderizado, usa mejor dispocisión skill frontend-design, diseño responsive. Elaboración de nueva paleta de colores, frontend optimista y rápido en carga, almacenando datos en cache
- [ ] Realizar una mejor orquestación con modelos de google y organización visual de su trabajo, donde se vea el flujo de las activdades de los modelo de googles visual de su trabajo. Separación de backend listo para subir a la nube de google. respectando una arquitectua monolito modular para desglosar rápido. Para mejorar la orquestación y manejo de responsabilidades puede añadir inspiración de /home/diego/Documentos/trabajo/aws-unicorp-docs o /home/diego/Documentos/trabajo, ojo no alterar esos repositorios solo entrar en modo lectura.
- [ ] Añadir endpoint para mcp y probarlo en local con cloudflare tunnel. las nuevas funcionalidades del mcp deben respectar las nuevas caracteristicas de mcp 2.0, investigar con context7 o firecrawl para esto.

## Estado actual (consolidado en `main`)

- **Actividad 1 (Plan B — `frontend-next/`):** en progreso, inconclusa. Completada B1 (scaffold React + Bun + Vite + Oxlint) y entrega inicial de B2 (dirección visual «La cajonera», tokens OKLCH, `DESIGN.md`, componentes base); ronda 1 de correcciones de B2 inconclusa (se aplicaron tonos `fiado`/`persistencia` y `--t-xs`, pendientes el resto de ajustes visuales/accesibilidad/capturas). Faltan B3–B8.
- **Actividad 2 (Plan A — `backend/`):** en progreso, inconclusa. Completadas A1 (tests en pytest), A2 (contrato API, comandos idempotentes y eventos SSE) y A3 (monolito modular, `pydantic-settings`, `import-linter` y puerto de trazas). Faltan A4 (ADK + Vertex AI), A5 (cola asíncrona Cloud Tasks + SSE), A6 (despliegue GCP) y A7 (cierre).
- **Actividad 3 (Plan C — MCP):** sin iniciar (C1–C5 pendientes; depende de A4).
