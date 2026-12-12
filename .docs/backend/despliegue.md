# Despliegue API-only de GemMype

## Arquitectura

- Backend: FastAPI y Google ADK en Cloud Run.
- Frontend: React, Vite y npm en Firebase Hosting.
- Persistencia: Firestore Native.
- Procesamiento asincrono: Cloud Tasks.
- Inteligencia artificial: Vertex AI.
- Credenciales: Secret Manager y service accounts.

## Construccion local

Desde la raiz del repositorio:

    docker build -t gemmype-api:a6 -f backend/Dockerfile backend

    docker run --rm -p 127.0.0.1:8080:8080 gemmype-api:a6

La imagen no contiene el frontend y utiliza un usuario no root.
Las dependencias se instalan desde uv.lock.

## Contrato API

| Metodo | Ruta | Uso |
|---|---|---|
| GET | /api/salud | Estado de la API |
| GET | /api/panel | Datos de una tienda |
| GET | /api/tiendas | Listado administrativo |
| POST | /api/panel/comandos | Escrituras idempotentes |
| GET | /api/panel/eventos | Streaming SSE |
| POST | /api/mensaje | Simulador local |
| GET | /openapi.json | Contrato OpenAPI |

## Comunicacion con React

Configura `VITE_API_BASE_URL` con el origen HTTPS de Cloud Run antes de ejecutar `npm run build` en `frontend-next/`. Publica `dist/` y configura las rutas de la SPA para servir `index.html` en enlaces directos como `/panel`.

En desarrollo, deja `VITE_API_BASE_URL` vacío. Vite usa el proxy `/api` hacia `http://127.0.0.1:8000` por defecto. Para otro puerto, configura `GEMMYPE_API_PORT` en el entorno del frontend.

El backend debe configurar CORS_ORIGINS con los origenes
exactos autorizados de Firebase Hosting.

CORS no sustituye la autenticacion.

## Autenticacion

- X-Panel-Token: acceso del dueno.
- X-Panel-Clave: acceso administrativo.
- Last-Event-ID: cursor de reconexion SSE.

SSE se consume mediante fetch streaming porque necesita
cabeceras de autenticacion.

El token del dueno se entrega por WhatsApp en el fragmento
de PANEL_PUBLIC_URL. El frontend debe recuperarlo, quitar
el fragmento de la URL y usarlo como cabecera.

Nunca incluir credenciales administrativas en el bundle React.

## Configuracion GCP

Valores no secretos previstos:

    GEMMYPE_STORE=firestore
    GEMMYPE_COLA=cloudtasks
    GOOGLE_GENAI_USE_VERTEXAI=TRUE
    GOOGLE_CLOUD_PROJECT=gdp-event-y37umq
    CLOUD_TASKS_LOCATION=southamerica-east1
    CLOUD_TASKS_QUEUE=gemmype-webhooks
    ENABLE_DEMO_API=0

Valores por confirmar en infraestructura:

- GOOGLE_CLOUD_LOCATION
- GEMINI_MODEL_PERCEPCION
- GEMINI_MODEL_ORQUESTADOR
- CLOUD_TASKS_SERVICE_URL
- CLOUD_TASKS_SERVICE_ACCOUNT
- PANEL_PUBLIC_URL
- CORS_ORIGINS

Los dominios y modelos deben verificarse antes del despliegue.

## Secretos

Configurar en Secret Manager las credenciales de Meta
y los secretos del panel. No versionar archivos .env,
tokens ni claves JSON.

La identidad de runtime requiere permisos sobre Vertex AI,
Firestore, Secret Manager y Cloud Tasks.

El encolador requiere iam.serviceAccounts.actAs sobre
la identidad OIDC utilizada por Cloud Tasks.

## Coordinacion del corte

A6 prepara la API desacoplada. No activar el corte en
produccion antes de coordinar D1, B7 y D5.

Los probes, logging estructurado y lifespan de D1 deben
conservarse al integrar las ramas.

La CSP del frontend se configura en Firebase Hosting.

## Validacion pendiente en GCP

- Verificar disponibilidad de los modelos Vertex AI.
- Ejecutar el backend con su service account de runtime.
- Enviar un webhook de prueba autorizado.
- Confirmar la creacion y entrega de una tarea Cloud Tasks.
- Verificar persistencia y trazas en Firestore.
- Verificar conexion del frontend y streaming SSE.
- Revisar logs sin secretos ni informacion personal.

La validacion local no acredita estas pruebas de infraestructura.

## Alcance

La automatizacion CI/CD, WIF, Artifact Registry, rollout
y rollback corresponde al Plan D.

El simulador publico necesita una estrategia de acceso
y control de costos antes de habilitar ENABLE_DEMO_API.
