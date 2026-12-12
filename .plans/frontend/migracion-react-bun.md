# Plan B: frontend React con Bun, Vite (Rolldown), React Compiler y Oxlint

- **Actividad:** 1 de `docs/actividades.md`
- **Rama:** `feat/react-frontend` (tarea nueva)
- **Depende de:** Plan A, fase A2 (contrato API)
- **Estado:** en progreso (B1 completada; B2 inconclusa en ronda 1; B3–B8 pendientes en `frontend-next/`)

## Contexto
Hoy hay dos interfaces sin build:
- `frontend/panel.html` + `panel.js`: React 18 UMD con `htm`, polling cada 2.5 s y solo lectura.
- `frontend/index.html`: el simulador, 907 líneas inline, con CDN y una copia en JS del motor de negocio.

Las dos duplican CSS y paleta. El objetivo:
- Una sola app React moderna, responsive, con paleta nueva.
- Carga instantánea desde caché, escrituras optimistas y el flujo de los agentes de Google en vivo.

## Skills
- `impeccable`: dirección visual, paleta, DESIGN.md y auditoría.
- `frontend-ui-engineering`, `modern-web-guidance`, `performance-optimization`.
- `context7`: Vite, React Compiler, TanStack Query (persistencia y mutaciones optimistas), vite-plugin-pwa, Oxlint, Firebase Hosting.
- Revisión final: `code-review-and-quality`.

## Métricas de éxito
1. `bun run lint` (oxlint): 0 errores. `bun run build`: sin warnings.
2. JS inicial comprimido con gzip por debajo de 150 KB.
3. Lighthouse mobile: Performance ≥ 90, Accessibility ≥ 95, Best Practices ≥ 95. LCP menor a 2 s.
4. En la segunda carga, la UI se pinta desde caché antes de que responda la red. Se comprueba con Playwright y la red lenta.
5. Las mutaciones optimistas se ven al instante y se revierten ante un 4xx o 5xx.
6. axe: 0 problemas serious o critical. Todos los pares de tokens texto/fondo cumplen contraste AA.
7. Playwright a 375, 768 y 1280 px: login, panel, tiendas, agentes y simulador sin errores en consola.
8. CSP sin `unsafe-inline` en `script-src`. Ninguna respuesta de `/api` queda en la caché del service worker.

## Estructura
```
frontend/
  package.json, bun.lock, vite.config.js, .oxlintrc.json, index.html
  firebase.json              hosting: headers (CSP, nosniff, no-referrer), SPA rewrite
  public/                    privacidad.html, iconos, manifest
  src/
    main.jsx
    app/                     router.jsx (react-router), query-client.js, providers
    shared/
      api/                   cliente fetch tipado desde backend/openapi.json, SSE por fetch streaming
      auth/                  fragmento #t/#k → sessionStorage → headers X-Panel-*
      ui/                    componentes base (Card, Tabs, Button, Badge, Stat, Empty)
      styles/tokens.css      tokens OKLCH claro/oscuro
    features/
      panel/                 KPIs, inventario, fiados, historial, CSV seguro, comandos
      tiendas/               vista admin de todas las tiendas
      agentes/               flujo visual en vivo de las ejecuciones ADK
      simulador/             cliente de /api/mensaje, cola offline, grabación de audio
```

## Fases

### B1. Scaffold (completada)
- `bun create vite frontend-next --template react` (y luego reemplaza `frontend/`). Agregar `@vitejs/plugin-react` + `babel-plugin-react-compiler`, Vite con Rolldown, `oxlint` y los scripts `dev/build/preview/lint/test`.
- Proxy de dev `/api` → `localhost:8080`.
- **Commit:** `chore(frontend): scaffold React app with Bun, Vite and Oxlint`

### B2. Dirección visual (inconclusa — ronda 1 parcial)
- Con `impeccable`: paleta nueva en OKLCH, partiendo de la identidad WhatsApp + Gemini pero sin copiar la actual. Tipografía, escala de espacios y radios, breakpoints mobile-first, modos claro y oscuro, `prefers-reduced-motion`.
- **Resultado:** `frontend/DESIGN.md` + `src/shared/styles/tokens.css`. Se presenta al usuario para su visto bueno antes de B4.
- **Commit:** `feat(frontend): add design tokens and DESIGN.md`

### B3. Capa compartida (pendiente)
- **Cliente API:** generado o tipado desde `backend/openapi.json` (A2). Maneja 401 y 404 limpiando la credencial y la caché, y 429 con un aviso.
- **Auth:** igual que hoy. El fragmento `#t=` o `#k=` se guarda en sessionStorage y se borra con `history.replaceState`.
- **TanStack Query:**
  - `staleTime` corto con revalidación en foco.
  - Polling como respaldo cuando no hay SSE.
  - `persistQueryClient` con una clave derivada del hash de la credencial; se borra al hacer logout o al recibir 401.
- **SSE:** `fetch` streaming con headers de auth y reconexión con backoff.
- **Commit:** `feat(frontend): add API client, auth and cached query layer`

### B4, B5 y B6: pendientes, en paralelo, cada una en su worktree

**B4. Panel y tiendas**
- Port de `Tienda`, `Dashboard`, `PorHora`, `Todas` y `Telefono` a componentes por feature.
- Export CSV con protección contra fórmulas.
- Escrituras optimistas con `useMutation`: ajustar stock y registrar abono, con `idempotency_key`, `onMutate`/rollback e invalidación.
- **Commit:** `feat(panel): port panel views with optimistic commands`

**B5. Flujo visual de agentes**
- Timeline o grafo en vivo por cada ejecución: entrada → percepción → orquestador (tools propuestas) → validador (aceptadas y descartadas) → persistencia.
- Muestra modelo, ms y tokens por paso, y anima solo transform y opacity.
- Se alimenta de los eventos SSE de A2, con el historial de ejecuciones recientes.
- **Commit:** `feat(agentes): live agent execution flow`

**B6. Simulador**
- Pasa a ser cliente de `/api/mensaje` (API demo) y elimina el motor de negocio duplicado en JS.
- Conserva los escenarios, la cola offline con replay y la grabación de audio.
- **Commit:** `feat(simulador): port simulator as backend client`

### B7. PWA y configuración de Firebase Hosting (pendiente)
- `vite-plugin-pwa` (Workbox): precache desde el manifest del build y NetworkOnly para `/api/**`.
- `firebase.json` con CSP, headers de seguridad y rewrite SPA. La API se llama directo al dominio de Cloud Run vía `VITE_API_BASE_URL`, con CORS en allowlist (Plan A6).
- Promover `frontend-next/` a `frontend/` y eliminar los archivos legacy: `panel.html`, `panel.js`, `sw.js`, `vendor/` e `index.html` viejo.
- **Nota de alcance:** la automatización de despliegues continuos a Firebase Hosting en `main` y los Preview Channels en PRs se gestiona en **Plan D (`D5`)**.
- **Commit:** `chore(frontend): add PWA and Firebase Hosting config`

### B8. Verificación, code review y cierre (pendiente)
- Playwright MCP: recorrer los flujos a 3 anchos, revisar la consola y la red, y probar la caché con la red lenta.
- Lighthouse y axe.
- Revisión `code-review-and-quality` y auditoría `impeccable` contra las 8 métricas.
- Documentación en `.docs/frontend/`: `arquitectura.md`, `cache-y-optimismo.md` y `despliegue.md`.
- Registrar el cierre en Engram.

## Archivos afectados
- **Se eliminan:** `frontend/{index.html, panel.html, panel.js, sw.js, vendor/*}`
- **Se conserva:** `frontend/privacidad.html` (pasa a `public/`)
- **Nuevos:** todo lo de la estructura anterior
- **Cambia:** `README.md` (cómo correr y desplegar)

## Riesgos
- SSE a través de proxies: por eso se llama directo a Cloud Run y no por el rewrite de Hosting.
- React Compiler puede romper componentes que mutan props. Se resuelve con la regla de lint del compiler y probando cada feature.
