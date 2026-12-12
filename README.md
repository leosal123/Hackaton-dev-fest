# GemMype

Asistente de gestión para bodegas y pequeños negocios que funciona por WhatsApp.

El dueño manda un audio, una foto de una boleta o un mensaje como «vendí 3 cajas de leche y le fié arroz a la señora María», y GemMype lo registra como venta, gasto, fiado o movimiento de inventario. Todo queda en un panel web que se actualiza en vivo.

Proyecto para el DevFest Hackathon (tracks: agentes de IA, IA multimodal e IA local).

## Cómo funciona

```
WhatsApp ──> webhook (firma) ──> cola (inline o Cloud Tasks)
                                        │
                                        ▼
                                 pipeline ADK
                    percepción → orquestador → validador
                                        │
                                        ▼
                                   Firestore ──> panel web (React)
                                        ▲
                           cliente MCP ─┘
```

1. Meta envía el mensaje al webhook. Antes de leerlo se comprueba la firma `X-Hub-Signature-256`. El webhook responde en cuanto la cola acepta el lote.
2. En local la cola es una tarea en segundo plano (`GEMMYPE_COLA=inline`). En Cloud Run el mensaje va a Cloud Tasks y el trabajador interno verifica un token OIDC antes de procesarlo.
3. Si hay foto o audio, el agente de percepción (`gemini-3.5-flash`) lo describe. El orquestador (`gemini-3.5-flash-lite` por defecto) elige herramientas (`registrar_venta`, `registrar_gasto`, `registrar_fiado`, `consultar_tipo_boleta`, etc.). El validador no llama a un modelo: revisa que el producto exista y que cantidades y montos estén en rango, y es el único que puede dejar salir una operación.
4. Si algo es ambiguo, como una boleta que puede ser compra o gasto, pregunta por WhatsApp con botones.
5. El resultado se guarda en Firestore, un documento por tienda, y el panel lo muestra. El panel escucha `/api/panel/eventos` (SSE). Si ese flujo no está conectado, TanStack Query hace polling.

Un solo despliegue atiende a todas las tiendas. Cada número de WhatsApp es una tienda: el dueño escribe «hola», elige su rubro y el nombre del negocio, y queda dado de alta con el catálogo de su rubro.

En desarrollo se usa `GEMINI_API_KEY`. En Cloud Run la API puede usar Vertex AI (`GOOGLE_GENAI_USE_VERTEXAI=TRUE`) con la cuenta de servicio del servicio.

## Estructura

```
backend/
  app/
    main.py        arma la app: cabeceras, rutas, salud y transporte MCP
    config.py      única fuente de las variables de entorno (pydantic-settings)
    shared/        reloj y zona horaria
    modules/
      agentes/     pipeline ADK y validación de lo que propone el modelo
      whatsapp/    webhook de Meta, alta de tiendas, comandos y respuestas
      negocio/     reglas de negocio y almacenamiento (Firestore o archivo local)
      acceso/      enlaces firmados del panel y tokens MCP
      panel/       rutas del panel en vivo
      trazas/      eventos de ejecución y SSE
      cola/        cola inline (local) o Cloud Tasks
      mcp/         servidor MCP de cada tienda
  seed_demo.py     crea o borra tiendas de ejemplo
  tests/           pruebas del webhook, de la cola, de MCP y de seguridad
  Dockerfile       imagen de la API (contexto: backend/)
frontend-next/     panel React con Vite
frontend/          cliente HTML anterior
presentacion/      diapositivas del DevFest (se publican en /presentacion/)
docs/              informe técnico, guía del equipo y actividades
.docs/             arquitectura, agentes, cola, MCP y despliegue
scripts/preparar-hosting.mjs
Dockerfile         imagen de la API desde la raíz del repo
```

## Stack

| Parte | Tecnología |
|---|---|
| IA | Google ADK y Gemini (`gemini-3.5-flash` en percepción, `gemini-3.5-flash-lite` en el orquestador). Clave de AI Studio en local; Vertex AI en Cloud Run |
| Backend | Python 3.12, FastAPI |
| Cola | Tarea inline en local; Cloud Tasks en la nube |
| Hosting de la API | Google Cloud Run (`southamerica-east1`) |
| Datos | Firestore (modo Native) |
| Secretos | Secret Manager |
| Panel | React 19 y Vite (npm) |
| Canal | WhatsApp Cloud API (Meta) |
| Integración | Servidor MCP (`mcp` 2.3.0) en `/mcp` |

## Correr en local

Requiere Python 3.12, uv y Node.js 22.12 o posterior.

En una terminal, desde la raíz del proyecto:

```powershell
cd backend
Copy-Item .env.example .env
uv sync --locked
uv run --locked uvicorn app.main:app --port 8000
```

Completa `.env` según el flujo que quieras probar. El modo `GEMMYPE_STORE=archivo` usa un almacén local. `GEMMYPE_COLA=inline` acepta el webhook y procesa el mensaje en una tarea en segundo plano de esa petición. El simulador requiere `ENABLE_DEMO_API=1` y una configuración válida de Gemini.

En otra terminal:

```powershell
cd frontend-next
npm ci
npm run dev
```

Abre http://localhost:5173. La portada está en `/`, el alta del equipo en `/entrar`, el panel en `/panel`, las tiendas en `/tiendas`, el recorrido de los agentes en `/agentes` y el simulador en `/simulador`. El simulador envía el texto, la foto o el audio a `POST /api/mensaje`. Si cortas la señal, el mensaje queda en una cola local y se reenvía al volver la conexión.

El fragmento `#t=` o `#k=` se guarda en `sessionStorage` y se quita de la URL. Un 401, o un 404 al leer el panel, las tiendas o los eventos, borra la credencial y la caché. Un 429 muestra un aviso y no cierra la sesión. La caché de TanStack Query usa una clave derivada del hash de la credencial, se revalida al volver a la pestaña y hace polling solo cuando el flujo SSE de `/api/panel/eventos` no está conectado.

La presentación se abre aparte:

```powershell
cd presentacion
npm ci
npm run dev
```

### Pruebas

Desde `backend/`, ejecuta `uv run --locked pytest`, `uv run --locked ruff check .` y `uv run --locked lint-imports`. Desde `frontend-next/`, ejecuta `npm run lint`, `npm test` y `npm run build`.

## Publicar el frontend en Firebase Hosting

El frontend principal se abre en [gdp-event-y37umq.firebaseapp.com](https://gdp-event-y37umq.firebaseapp.com/), el mismo proyecto de Google Cloud donde corre la API. Firebase Hosting sirve React y reenvía `/api/*` al servicio `gemmype` de Cloud Run en el mismo origen de la SPA, así que `VITE_API_BASE_URL` puede quedar sin configurar. Si la configuras con la URL `https://…run.app`, la CSP del hosting ya permite esa conexión; agrega el origen de la SPA a `CORS_ORIGINS` del backend.

`.firebaserc` asocia el destino de hosting `web` con el sitio de cada proyecto: `gdp-event-y37umq` (predeterminado) y `proyect-mype`. Desde la raíz, con Node.js y Firebase CLI autenticada:

```powershell
firebase deploy --only hosting
firebase deploy --only hosting --project proyect-mype
```

Antes de publicar, Firebase ejecuta `node scripts/preparar-hosting.mjs`: instala dependencias si faltan, compila `frontend-next` y `presentacion`, y copia la presentación en `frontend-next/dist/presentacion`. La presentación se sirve en `/presentacion/`. Cloud Run tiene su propio despliegue de la API. Para que WhatsApp entregue enlaces de dueño de la SPA, la API debe usar su ruta HTTPS `/panel` como `PANEL_PUBLIC_URL`.

[Guía de despliegue de la API](.docs/backend/despliegue.md) · [Arquitectura](.docs/backend/arquitectura.md) · [Agentes](.docs/backend/agentes.md) · [Cola](.docs/backend/cola.md) · [Servidor MCP](.docs/mcp/servidor.md)

## Comandos por WhatsApp

| Mensaje | Qué hace |
|---|---|
| `hola` | Inicia el alta: rubro y nombre del negocio |
| `panel` | Envía el enlace personal al panel (vale 7 días) |
| `panel nuevo` | Invalida el enlace anterior y envía uno nuevo |
| `mcp` | Envía la URL `/mcp` y un token Bearer de esa tienda (vale 30 días) |
| `mcp nuevo` | Invalida los tokens MCP anteriores y envía uno nuevo |
| `ayuda` | Lista los comandos |
| `/reiniciar` | Borra los datos de la tienda (pide confirmación, vence en 5 minutos) |

El alta, los comandos y el onboarding no pasan por el pipeline de agentes.

## Panel

- **Dueño:** abre el enlace que recibe por WhatsApp y ve solo su tienda: resumen, inventario, fiados, chat e historial.
- **Equipo o jurado:** `/entrar` con el código `PANEL_CLAVE`. Ve todas las tiendas en `/tiendas` y el recorrido de cada ejecución en `/agentes` (percepción, orquestador, validador y persistencia, con modelo, duración y tokens).

Para la demo hay tiendas de ejemplo marcadas como simuladas:

```powershell
cd backend
uv run --locked python seed_demo.py                       # muestra lo que haría
uv run --locked python seed_demo.py --confirmar           # las crea
uv run --locked python seed_demo.py --borrar --confirmar  # las borra
```

Con `GEMMYPE_STORE=firestore` escriben en la base real.

## MCP

El dueño conecta un cliente MCP a su tienda con el token que recibe al escribir `mcp`. El token no abre el panel, y `panel nuevo` no lo revoca.

Las herramientas fijas leen inventario, fiados, KPIs y movimientos, y escriben venta, gasto, abono y ajuste de stock. Cada escritura lleva `idempotency_key` y pasa por el mismo validador que WhatsApp. También puede proponer una función propia; queda en estado `propuesta` hasta que el dueño la aprueba. El detalle está en [servidor MCP](.docs/mcp/servidor.md) y [funciones custom](.docs/mcp/funciones-custom.md).

## Seguridad

- Las credenciales viven en `.env` (local) y en Secret Manager (nube). `.env` no se sube al repo.
- Se verifica la firma de Meta en cada mensaje y solo responden los números autorizados (`REGISTRO_ABIERTO=0` por defecto).
- El enlace de cada dueño va firmado con HMAC y solo abre su tienda. El token MCP es otro alcance (`mcp`) y solo abre `/mcp`.
- `/mcp` rechaza hosts y orígenes fuera de `MCP_ALLOWED_HOSTS` y `MCP_ALLOWED_ORIGINS`. El cuerpo de una petición MCP no puede superar 1 MiB.
- Lo que devuelve Gemini se valida antes de guardar. Las fotos y audios se tratan como datos, no como instrucciones.
- Límites: 150 mensajes por tienda al día, 50 tiendas como máximo, intentos fallidos al panel limitados por IP. Solo las primeras 10 propuestas de función custom del día llegan al modelo.
- `POST /internal/tareas/procesar` solo existe con `GEMMYPE_COLA=cloudtasks` y exige el ID token de la cuenta de servicio configurada.
- `/api/mensaje` (el simulador) está apagado salvo que se active `ENABLE_DEMO_API=1`.

## Límites conocidos

- No hay pruebas de carga. La escalabilidad es de diseño: Cloud Run escala por tráfico y cada tienda es un documento.
- Los límites por minuto y las cachés viven en la memoria de cada instancia, no son globales.
- El panel general lee todas las tiendas. Con miles habría que paginar y guardar totales precalculados.
- El acceso del equipo es una clave compartida. En producción iría Firebase Auth.
- El aviso de stock bajo sale en la respuesta de la operación que lo provoca. No hay un aviso espontáneo si nadie escribe.
- El número de prueba de Meta solo envía a 5 destinatarios verificados y su token dura 24 horas.

## Siguientes pasos

- Alertas de stock bajo enviadas por WhatsApp sin que el dueño escriba.
- Cierre del día enviado por WhatsApp, además del resumen que ya acompaña cada operación y de la herramienta MCP `resumen_del_dia`.
- Registro sin conexión con Gemma en el navegador y sincronización posterior.
- Firebase Auth para el panel.
- Límites de uso compartidos entre instancias y paginación del listado de tiendas.
