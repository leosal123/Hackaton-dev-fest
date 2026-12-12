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
    main.py        arma la app: cabeceras de seguridad, rutas y frontend estático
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
frontend/
  panel.html       panel en vivo (React, sin paso de build)
  panel.js
  vendor/          React y htm servidos desde el propio servidor
  sw.js            caché para abrir el panel sin conexión
  index.html       simulador local del chat (no usa WhatsApp real)
  privacidad.html  política de privacidad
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
| Panel | React 18 con htm, sin build |
| Canal | WhatsApp Cloud API (Meta) |

## Correr en local

Requiere Python 3.12.

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Completa `.env` con tus valores. Sin `GEMMYPE_STORE` los datos se guardan en `backend/data/estado.json`, así que no hace falta Google Cloud para probar.

- Panel: http://localhost:8000/panel.html
- Simulador del chat: http://localhost:8000 (necesita `ENABLE_DEMO_API=1` en `.env`)

### Pruebas

```powershell
cd backend
.\.venv\Scripts\python tests\test_webhook.py
.\.venv\Scripts\python tests\test_seguridad.py
```

No usan red ni Gemini real. Cada una termina en `TODO OK`.

## Desplegar en Cloud Run

Una sola vez por proyecto:

```powershell
gcloud services enable run.googleapis.com firestore.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
gcloud firestore databases create --location=southamerica-east1
```

Crea en Secret Manager: `GEMINI_API_KEY`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_ACCESS_TOKEN`, `META_APP_SECRET`, `WHATSAPP_ALLOWED_NUMBERS`, `PANEL_CLAVE` y `PANEL_SECRETO`. La cuenta de servicio de Cloud Run necesita los roles *Secret Manager Secret Accessor* y *Cloud Datastore User*.

Desde la raíz del repo:

```powershell
gcloud run deploy gemmype --source . --region southamerica-east1 --allow-unauthenticated `
  --set-env-vars "GEMMYPE_STORE=firestore,WHATSAPP_PHONE_NUMBER_ID=TU_ID,PUBLIC_URL=https://TU-SERVICIO.run.app" `
  --set-secrets "GEMINI_API_KEY=GEMINI_API_KEY:latest,WHATSAPP_VERIFY_TOKEN=WHATSAPP_VERIFY_TOKEN:latest,WHATSAPP_ACCESS_TOKEN=WHATSAPP_ACCESS_TOKEN:latest,META_APP_SECRET=META_APP_SECRET:latest,WHATSAPP_ALLOWED_NUMBERS=WHATSAPP_ALLOWED_NUMBERS:latest,PANEL_CLAVE=PANEL_CLAVE:latest,PANEL_SECRETO=PANEL_SECRETO:latest"
```

`--allow-unauthenticated` hace falta porque Meta llama al webhook sin credenciales de Google. La protección es la firma de Meta y la lista de números autorizados.

Luego, en Meta → WhatsApp → Configuration → Webhook: Callback URL `https://TU-SERVICIO.run.app/webhook/whatsapp`, el verify token, y suscribir el campo `messages`. La app de Meta también debe estar suscrita a la cuenta de WhatsApp Business (`POST /{WABA_ID}/subscribed_apps`).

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
- **Equipo o jurado:** `/panel.html` con el código `PANEL_CLAVE`. Ve todas las tiendas.

Para la demo hay tiendas de ejemplo marcadas como simuladas:

```powershell
cd backend
py seed_demo.py                       # muestra lo que haría
py seed_demo.py --confirmar           # las crea
py seed_demo.py --borrar --confirmar  # las borra
```

Con `GEMMYPE_STORE=firestore` escriben en la base real.

## Seguridad

- Las credenciales viven en `.env` (local) y en Secret Manager (nube). `.env` no se sube al repo.
- Se verifica la firma de Meta en cada mensaje y solo responden los números autorizados (`REGISTRO_ABIERTO=0` por defecto).
- El enlace de cada dueño va firmado con HMAC y solo abre su tienda.
- Lo que devuelve Gemini se valida antes de guardar. Las fotos y audios se tratan como datos, no como instrucciones.
- Límites: 150 mensajes por tienda al día, 50 tiendas como máximo, intentos fallidos al panel limitados por IP.
- El panel tiene CSP estricta y carga solo scripts propios.
- `/api/mensaje` (el simulador) está apagado salvo que se active `ENABLE_DEMO_API=1`.

## Límites conocidos

- No hay pruebas de carga. La escalabilidad es de diseño: Cloud Run escala por tráfico y cada tienda es un documento.
- Los límites por minuto y las cachés viven en la memoria de cada instancia, no son globales.
- El panel general lee todas las tiendas. Con miles habría que paginar y guardar totales precalculados.
- El acceso del equipo es una clave compartida. En producción iría Firebase Auth.
- El número de prueba de Meta solo envía a 5 destinatarios verificados y su token dura 24 horas.
- El panel abre sin conexión mostrando lo último visto, pero registrar requiere internet. No hay IA corriendo en el dispositivo.

## Siguientes pasos

- Alertas de stock bajo enviadas por WhatsApp sin que el dueño pregunte.
- Resumen diario y margen por producto.
- Registro sin conexión con Gemma en el navegador y sincronización posterior.
- Cola de procesamiento (Cloud Tasks) para el webhook y Firebase Auth para el panel.
