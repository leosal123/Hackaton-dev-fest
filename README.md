# GemMype

Asistente de gestión para bodegas y pequeños negocios que funciona por WhatsApp.

El dueño manda un audio, una foto de una boleta o un mensaje como «vendí 3 cajas de leche y le fié arroz a la señora María», y GemMype lo registra como venta, gasto, fiado o movimiento de inventario. Todo queda en un panel web que se actualiza en vivo.

Proyecto para el DevFest Hackathon (tracks: agentes de IA, IA multimodal e IA local).

## Cómo funciona

```
WhatsApp ──> Cloud Run (FastAPI) ──> Gemini (Function Calling)
                    │                       │
                    │      propone acciones ┘
                    ▼
             validación propia ──> Firestore ──> panel web (React)
```

1. Meta envía el mensaje al webhook. Antes de leerlo se comprueba la firma `X-Hub-Signature-256`.
2. Gemini recibe el texto, la foto o el audio junto con el catálogo de la tienda y elige qué herramientas usar (`registrar_venta`, `registrar_gasto`, `registrar_fiado`, etc.).
3. Nada de lo que propone el modelo se guarda directamente: el backend revisa que el producto exista, que las cantidades y montos estén en rango y descarta el resto.
4. Si algo es ambiguo, como una boleta que puede ser compra o gasto, pregunta por WhatsApp con botones.
5. El resultado se guarda en Firestore, un documento por tienda, y el panel lo muestra.

Un solo despliegue atiende a todas las tiendas. Cada número de WhatsApp es una tienda: el dueño escribe «hola», elige su rubro y el nombre del negocio, y queda dado de alta con el catálogo de su rubro.

## Estructura

```
backend/
  app/
    main.py        arma la app: cabeceras de seguridad, rutas y transporte MCP
    config.py      única fuente de las variables de entorno (pydantic-settings)
    shared/        reloj y zona horaria
    modules/
      agentes/     llamada a Gemini y validación de lo que propone
      whatsapp/    webhook de Meta, alta de tiendas, comandos y respuestas
      negocio/     reglas de negocio y almacenamiento (Firestore o archivo local)
      acceso/      enlaces firmados para el panel de cada dueño
      panel/       rutas del panel en vivo
      trazas/      contrato de los eventos de ejecución
  seed_demo.py     crea o borra tiendas de ejemplo
  tests/           pruebas del webhook y de seguridad
frontend-next/     aplicación React con Vite
frontend/          cliente HTML anterior
docs/
  informe-tecnico.md
  guia-del-equipo.md
Dockerfile
```

## Stack

| Parte | Tecnología |
|---|---|
| IA | Gemini API (`gemini-3.5-flash-lite`), claves desde Google AI Studio |
| Backend | Python 3.12, FastAPI |
| Hosting | Google Cloud Run |
| Datos | Firestore (modo Native) |
| Secretos | Secret Manager |
| Panel | React y Vite (npm) |
| Canal | WhatsApp Cloud API (Meta) |

## Correr en local

Requiere Python 3.12, uv y Node.js 24.

En una terminal, desde la raíz del proyecto:

```powershell
cd backend
Copy-Item .env.example .env
uv sync --locked
uv run --locked uvicorn app.main:app --port 8000
```

Completa `.env` según el flujo que quieras probar. El modo `GEMMYPE_STORE=archivo` usa un almacén local. El simulador requiere `ENABLE_DEMO_API=1` y una configuración válida de Gemini.

En otra terminal:

```powershell
cd frontend-next
npm ci
npm run dev
```

Abre http://localhost:5173. La entrada del panel está en `/entrar` y el simulador en `/simulador`. El simulador envía el texto, la foto o el audio a `POST /api/mensaje`. Si cortas la señal, el mensaje queda en una cola local y se reenvía al volver la conexión.

El fragmento `#t=` o `#k=` se guarda en `sessionStorage` y se quita de la URL. Un 401, o un 404 al leer el panel, las tiendas o los eventos, borra la credencial y la caché. Un 429 muestra un aviso y no cierra la sesión. La caché de TanStack Query usa una clave derivada del hash de la credencial, se revalida al volver a la pestaña y hace polling solo cuando el flujo SSE de `/api/panel/eventos` no está conectado.

### Pruebas

Desde `backend/`, ejecuta `uv run --locked pytest`, `uv run --locked ruff check .` y `uv run --locked lint-imports`. Desde `frontend-next/`, ejecuta `npm run lint`, `npm test` y `npm run build`.

## Publicar el frontend en Firebase Hosting

El frontend principal se abre en [gdp-event-y37umq.firebaseapp.com](https://gdp-event-y37umq.firebaseapp.com/), el mismo proyecto de Google Cloud donde corre la API. Firebase Hosting sirve React y reenvía `/api/*` al servicio `gemmype` de Cloud Run en el mismo origen de la SPA, así que `VITE_API_BASE_URL` puede quedar sin configurar. Si la configuras con la URL `https://…run.app`, la CSP del hosting ya permite esa conexión; agrega el origen de la SPA a `CORS_ORIGINS` del backend.

`.firebaserc` asocia el destino de hosting `web` con el sitio de cada proyecto: `gdp-event-y37umq` (predeterminado) y `proyect-mype`. Desde la raíz, con Node.js 24 y Firebase CLI autenticada:

```powershell
firebase deploy --only hosting
firebase deploy --only hosting --project proyect-mype
```

Antes de publicar, Firebase ejecuta `node scripts/preparar-hosting.mjs`: instala dependencias si faltan, compila `frontend-next` y `presentacion`, y copia la presentación en `frontend-next/dist/presentacion`. La presentación se sirve en `/presentacion/`. Cloud Run tiene su propio despliegue de la API. Para que WhatsApp entregue enlaces de dueño de la SPA, la API debe usar su ruta HTTPS `/panel` como `PANEL_PUBLIC_URL`.

[Guía de despliegue de la API](.docs/backend/despliegue.md)

## Comandos por WhatsApp

| Mensaje | Qué hace |
|---|---|
| `hola` | Inicia el alta: rubro y nombre del negocio |
| `panel` | Envía el enlace personal al panel (vale 7 días) |
| `panel nuevo` | Invalida el enlace anterior y envía uno nuevo |
| `ayuda` | Lista los comandos |
| `/reiniciar` | Borra los datos de la tienda (pide confirmación, vence en 5 minutos) |

## Panel

- **Dueño:** abre el enlace que recibe por WhatsApp y ve solo su tienda.
- **Equipo o jurado:** `/entrar` con el código `PANEL_CLAVE`. Ve todas las tiendas.

Para la demo hay tiendas de ejemplo marcadas como simuladas:

```powershell
cd backend
uv run --locked python seed_demo.py                       # muestra lo que haría
uv run --locked python seed_demo.py --confirmar           # las crea
uv run --locked python seed_demo.py --borrar --confirmar  # las borra
```

Con `GEMMYPE_STORE=firestore` escriben en la base real.

## Seguridad

- Las credenciales viven en `.env` (local) y en Secret Manager (nube). `.env` no se sube al repo.
- Se verifica la firma de Meta en cada mensaje y solo responden los números autorizados (`REGISTRO_ABIERTO=0` por defecto).
- El enlace de cada dueño va firmado con HMAC y solo abre su tienda.
- Lo que devuelve Gemini se valida antes de guardar. Las fotos y audios se tratan como datos, no como instrucciones.
- Límites: 150 mensajes por tienda al día, 50 tiendas como máximo, intentos fallidos al panel limitados por IP.
- `/api/mensaje` (el simulador) está apagado salvo que se active `ENABLE_DEMO_API=1`.

## Límites conocidos

- No hay pruebas de carga. La escalabilidad es de diseño: Cloud Run escala por tráfico y cada tienda es un documento.
- Los límites por minuto y las cachés viven en la memoria de cada instancia, no son globales.
- El panel general lee todas las tiendas. Con miles habría que paginar y guardar totales precalculados.
- El acceso del equipo es una clave compartida. En producción iría Firebase Auth.
- El número de prueba de Meta solo envía a 5 destinatarios verificados y su token dura 24 horas.

## Siguientes pasos

- Alertas de stock bajo enviadas por WhatsApp sin que el dueño pregunte.
- Resumen diario y margen por producto.
- Registro sin conexión con Gemma en el navegador y sincronización posterior.
- Firebase Auth para el panel.
