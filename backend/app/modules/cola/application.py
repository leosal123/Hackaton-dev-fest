from __future__ import annotations

import logging
from urllib.parse import urlsplit

from fastapi import BackgroundTasks, HTTPException
from google.auth.exceptions import GoogleAuthError, TransportError

from app import config
from app.modules.cola.domain.contratos import Cola, ColaNoDisponible, MensajeTarea
from app.modules.cola.infrastructure import oidc
from app.modules.cola.infrastructure.adaptadores import CloudTasksCola, InlineCola, Procesador

__all__ = ["Cola", "ColaNoDisponible", "MensajeTarea", "crear_cola", "validar_worker"]
log = logging.getLogger("gemmype.cola")


def _config_cloud(a: config.Ajustes) -> tuple[str, str, str, str, str]:
    audiencia = a.cloud_tasks_service_url.rstrip("/")
    url = urlsplit(audiencia)
    if not (a.google_cloud_project and a.cloud_tasks_location and a.cloud_tasks_queue and a.cloud_tasks_service_account):
        raise ColaNoDisponible("Configuracion de Cloud Tasks incompleta")
    if url.scheme != "https" or not url.hostname or url.path or url.query or url.fragment or url.username or url.password:
        raise ColaNoDisponible("CLOUD_TASKS_SERVICE_URL debe ser una URL HTTPS de servicio sin ruta")
    return a.google_cloud_project, a.cloud_tasks_location, a.cloud_tasks_queue, audiencia, a.cloud_tasks_service_account


def crear_cola(fondo: BackgroundTasks, procesar: Procesador) -> Cola:
    a = config.ajustes()
    if a.gemmype_cola == "inline" and not a.k_service:
        return InlineCola(fondo, procesar)
    if a.gemmype_cola == "cloudtasks":
        return CloudTasksCola(*_config_cloud(a))
    raise ColaNoDisponible("Modo de cola invalido o inline no permitido en Cloud Run")


async def validar_worker(cabecera: str) -> None:
    a = config.ajustes()
    if a.gemmype_cola != "cloudtasks":
        raise HTTPException(404, "No disponible")
    try:
        _, _, _, audiencia, cuenta = _config_cloud(a)
        valido = await oidc.autorizado(cabecera, audiencia, cuenta)
    except (ColaNoDisponible, TransportError):
        raise HTTPException(503, "Autenticacion interna no disponible") from None
    except (ValueError, GoogleAuthError):
        valido = False
    if not valido:
        raise HTTPException(401, "Credencial interna invalida")
