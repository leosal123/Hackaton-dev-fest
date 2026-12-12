"""
GemMype · API (FastAPI).

Arma la aplicación: cabeceras de seguridad, salud, el endpoint del simulador local,
el webhook de WhatsApp y el panel en vivo. También sirve el frontend, así la demo
vive en una sola URL de Cloud Run.

    agente.py     Gemini + validación de lo que propone el modelo
    whatsapp.py   webhook de Meta, alta de tiendas y respuestas por WhatsApp
    negocio.py    reglas del negocio y almacenamiento (Firestore o archivo local)
    acceso.py     enlaces firmados para el panel de cada dueño
    panel_api.py  rutas del panel en vivo

Desarrollo local:  py -m uvicorn main:app --reload   (desde backend/, con .env)
"""

from __future__ import annotations

import json
import logging
import os
import posixpath
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

try:  # .env opcional para desarrollo local
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

logging.basicConfig(level=logging.INFO)

import contratos  # noqa: E402
from app.modules.agentes.application import MODELO, consultar_gemini  # noqa: E402
from app.modules.panel import application as panel_api  # noqa: E402
from app.modules.trazas import application as eventos  # noqa: E402
from app.modules.whatsapp import application as whatsapp  # noqa: E402

MAX_BYTES = 6 * 1024 * 1024  # 6 MB: el cliente ya comprime las fotos a ~150 KB
MAX_TEXTO = 1000
MAX_CONTEXTO = 20_000
MIME_PERMITIDOS = {
    "image/jpeg", "image/png", "image/webp",
    "audio/ogg", "audio/webm", "audio/mpeg", "audio/mp3", "audio/wav", "audio/mp4", "audio/aac",
}
ORIGENES = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173"
).split(",") if o.strip()]


app = FastAPI(title="GemMype API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=ORIGENES, allow_methods=["GET", "POST"], allow_headers=["*"])

# CSP solo para el panel (index.html y privacidad.html llevan scripts inline y se romperían).
CSP_PANEL = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
             "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next: Any) -> Any:
    respuesta = await call_next(request)
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    respuesta.headers["X-Frame-Options"] = "DENY"
    # Se normaliza la ruta (mayúsculas, «//», «/./») para que /Panel.html o //panel.js no esquiven la CSP.
    ruta = "/" + posixpath.normpath(request.url.path).lower().lstrip("/")
    if ruta.startswith("/panel") and not ruta.startswith("/panel/"):
        respuesta.headers["Content-Security-Policy"] = CSP_PANEL
    return respuesta


@app.get("/api/salud", response_model=contratos.SaludRespuesta)
def salud() -> dict[str, Any]:
    return {"ok": True, "gemini": bool(os.getenv("GEMINI_API_KEY")), "modelo": MODELO}


@app.post("/api/mensaje", response_model=contratos.MensajeRespuesta, response_model_exclude_unset=True)
async def mensaje(
    texto: str = Form(""),
    contexto: str = Form("{}"),
    archivo: UploadFile | None = File(None),
) -> dict[str, Any]:
    # Falla cerrado: solo responde con ENABLE_DEMO_API=1 (simulador local). En Cloud Run la URL es pública
    # (Meta debe alcanzar el webhook) y este endpoint no tiene autenticación: cualquiera gastaría tu cuota de Gemini.
    if os.getenv("ENABLE_DEMO_API", "0") != "1":
        raise HTTPException(404, "No disponible")
    if len(texto) > MAX_TEXTO or len(contexto) > MAX_CONTEXTO:
        raise HTTPException(413, "Mensaje o contexto demasiado largo.")
    try:
        ctx = json.loads(contexto)
        catalogo = {str(k)[:40]: v for k, v in dict(ctx.get("inventario", {})).items()}
        fiados = dict(ctx.get("fiados", {}))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(400, "Contexto inválido.")

    media: tuple[bytes, str] | None = None
    if archivo is not None:
        mime = (archivo.content_type or "").split(";")[0].lower()
        if mime not in MIME_PERMITIDOS:
            raise HTTPException(415, f"Tipo de archivo no permitido: {mime or 'desconocido'}")
        datos = await archivo.read(MAX_BYTES + 1)
        if len(datos) > MAX_BYTES:
            raise HTTPException(413, "Archivo demasiado grande (máx. 6 MB).")
        media = (datos, mime)
    return await consultar_gemini(texto=texto, catalogo=catalogo, fiados=fiados, media=media)


app.include_router(whatsapp.crear_router(consultar_gemini))
app.include_router(panel_api.router)

_openapi_base = app.openapi


def _openapi_con_eventos() -> dict[str, Any]:
    esquema = _openapi_base()
    eventos.agregar_componentes(esquema)
    return esquema


app.openapi = _openapi_con_eventos  # type: ignore[method-assign]

# El backend también sirve el frontend: una sola URL para la demo
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
