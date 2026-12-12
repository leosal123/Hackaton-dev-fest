"""
GemMype · API (FastAPI).

Arma la aplicación: cabeceras de seguridad, salud, el endpoint del simulador local,
el webhook de WhatsApp y el panel en vivo. También sirve el frontend, así la demo
vive en una sola URL de Cloud Run.

    modules/agentes   Gemini + validación de lo que propone el modelo
    modules/whatsapp  webhook de Meta, alta de tiendas y respuestas por WhatsApp
    modules/negocio   reglas del negocio y almacenamiento (Firestore o archivo local)
    modules/acceso    enlaces firmados para el panel de cada dueño
    modules/panel     rutas del panel en vivo
    modules/trazas    contrato de los eventos de ejecución

Desarrollo local:  py -m uvicorn app.main:app --reload   (desde backend/, con .env)
"""

from __future__ import annotations

import json
import logging
import posixpath
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import config
from app.modules.agentes.application import MODELO, MensajeRespuesta, consultar_gemini
from app.modules.mcp import application as mcp_app
from app.modules.panel import application as panel
from app.modules.trazas.application import agregar_componentes
from app.modules.whatsapp import application as whatsapp

logging.basicConfig(level=logging.INFO)

MAX_BYTES = 6 * 1024 * 1024  # 6 MB: el cliente ya comprime las fotos a ~150 KB
MAX_TEXTO = 1000
MAX_CONTEXTO = 20_000
MIME_PERMITIDOS = {
    "image/jpeg", "image/png", "image/webp",
    "audio/ogg", "audio/webm", "audio/mpeg", "audio/mp3", "audio/wav", "audio/mp4", "audio/aac",
}
ORIGENES = [o.strip() for o in config.ajustes().cors_origins.split(",") if o.strip()]


class SaludRespuesta(BaseModel):
    ok: bool
    gemini: bool
    modelo: str


async def _avisar_funcion(numero: str, texto: str, opciones: list[tuple[str, str]]) -> bool:
    return await whatsapp._decir_botones(numero, texto, opciones)


mcp_app.configurar_notificador(_avisar_funcion)


@asynccontextmanager
async def _vida(_aplicacion: FastAPI) -> AsyncIterator[None]:
    mcp_app.aplicacion_http()
    administrador = mcp_app.session_manager()
    administrador._has_started = False
    async with administrador.run():
        yield


app = FastAPI(title="GemMype API", version="0.1.0", lifespan=_vida)
app.add_middleware(CORSMiddleware, allow_origins=ORIGENES, allow_methods=["GET", "POST"], allow_headers=["*"])

# CSP solo para el panel (index.html y privacidad.html llevan scripts inline y se romperían).
CSP_PANEL = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
             "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next: Any) -> Any:
    if request.url.path == "/mcp" or request.url.path.startswith("/mcp/"):
        if not mcp_app.transporte_permitido(request.headers.get("host"), request.headers.get("origin")):
            return JSONResponse({"error": "host_no_permitido"}, status_code=403)
        if request.scope.get("path") == "/mcp":
            request.scope["path"] = "/mcp/"
            request.scope["raw_path"] = b"/mcp/"
    respuesta = await call_next(request)
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    respuesta.headers["X-Frame-Options"] = "DENY"
    # Se normaliza la ruta (mayúsculas, «//», «/./») para que /Panel.html o //panel.js no esquiven la CSP.
    ruta = "/" + posixpath.normpath(request.url.path).lower().lstrip("/")
    if ruta.startswith("/panel") and not ruta.startswith("/panel/"):
        respuesta.headers["Content-Security-Policy"] = CSP_PANEL
    return respuesta


@app.get("/api/salud", response_model=SaludRespuesta)
def salud() -> dict[str, Any]:
    return {"ok": True, "gemini": bool(config.ajustes().gemini_api_key.get_secret_value()), "modelo": MODELO}


@app.post("/api/mensaje", response_model=MensajeRespuesta, response_model_exclude_unset=True)
async def mensaje(
    texto: str = Form(""),
    contexto: str = Form("{}"),
    archivo: UploadFile | None = File(None),
) -> dict[str, Any]:
    # Falla cerrado: solo responde con ENABLE_DEMO_API=1 (simulador local). En Cloud Run la URL es pública
    # (Meta debe alcanzar el webhook) y este endpoint no tiene autenticación: cualquiera gastaría tu cuota de Gemini.
    if config.ajustes().enable_demo_api != "1":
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
app.include_router(panel.router)
app.mount("/mcp", mcp_app.aplicacion_http())

_openapi_base = app.openapi


def _openapi_con_eventos() -> dict[str, Any]:
    esquema = _openapi_base()
    agregar_componentes(esquema)
    return esquema


app.openapi = _openapi_con_eventos  # type: ignore[method-assign]

# El backend también sirve el frontend: una sola URL para la demo
FRONTEND = Path(__file__).resolve().parent.parent.parent / "frontend"
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
