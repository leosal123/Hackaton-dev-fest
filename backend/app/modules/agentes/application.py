from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import HTTPException

from app import config
from app.modules.agentes.domain.contratos import MensajeRespuesta
from app.modules.agentes.domain.validacion import validar
from app.modules.agentes.infrastructure.herramientas import HERRAMIENTAS
from app.modules.agentes.infrastructure.pipeline import ejecutar_pipeline
from app.modules.agentes.infrastructure.telemetria import Seguimiento

__all__ = ["HERRAMIENTAS", "MODELO", "MensajeRespuesta", "Seguimiento", "consultar_gemini", "gemini_disponible", "validar"]

log = logging.getLogger("gemmype.agente")
MODELO = config.ajustes().gemini_model_orquestador or config.ajustes().gemini_model


def gemini_disponible() -> bool:
    ajustes = config.ajustes()
    if ajustes.google_genai_use_vertexai:
        return bool(ajustes.google_cloud_project and ajustes.google_cloud_location)
    return bool(ajustes.gemini_api_key.get_secret_value())


async def consultar_gemini(texto: str, catalogo: dict[str, Any], fiados: dict[str, Any], media: tuple[bytes, str] | None = None,
                          perfil: dict[str, Any] | None = None, seguimiento: Seguimiento | None = None, *,
                          modelos: dict[str, Any] | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    ajustes = config.ajustes()
    modelo = ajustes.gemini_model_orquestador or ajustes.gemini_model
    propia = seguimiento is None
    seguimiento = seguimiento or Seguimiento()
    await seguimiento.iniciar()
    try:
        if modelos is None and not gemini_disponible():
            raise HTTPException(503, "Configura las credenciales de Gemini o el proyecto y la ubicacion de Vertex AI.")
        resultado = await ejecutar_pipeline(texto, catalogo, fiados, media, perfil, ajustes.gemini_model_percepcion, modelo, seguimiento, modelos)
        resultado.update({"modelo": modelo, "ms": round((time.perf_counter() - t0) * 1000)})
    except HTTPException:
        if propia:
            await seguimiento.finalizar("error")
        raise
    except Exception as exc:
        if propia:
            await seguimiento.finalizar("error")
        log.exception("Fallo en el pipeline de agentes")
        raise HTTPException(502, "Gemini no pudo procesar el mensaje. Intenta de nuevo.") from exc
    if propia:
        await seguimiento.finalizar("ok")
    return resultado
