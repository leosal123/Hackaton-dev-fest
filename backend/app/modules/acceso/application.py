"""
GemMype · Acceso por tienda (multi-tenant sin contraseñas).

El dueño escribe «panel» por WhatsApp y recibe un enlace personal con un token firmado (HMAC-SHA256).
El token lleva el número de la tienda, una generación (para invalidar enlaces viejos) y su vencimiento.
Solo se puede fabricar con PANEL_SECRETO, que vive en Secret Manager.
Es la versión ligera para la demo; en producción este paso lo haría Firebase Auth.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from app import config


class SecretoNoConfigurado(Exception):
    pass


def _secreto() -> bytes:
    return config.ajustes().panel_secreto.get_secret_value().strip().encode()


def disponible() -> bool:
    return len(_secreto()) >= 16


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).decode().rstrip("=")


def _desb64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def crear_token(numero: str, generacion: int, dias: int = 7, alcance: str = "panel") -> str:
    if alcance not in ("panel", "mcp"):
        raise ValueError("alcance inválido")
    cuerpo = _b64(json.dumps({"n": numero, "g": generacion, "e": int(time.time()) + dias * 86400, "s": alcance},
                             separators=(",", ":")).encode())
    firma = _b64(hmac.new(_secreto(), cuerpo.encode(), hashlib.sha256).digest())
    return f"{cuerpo}.{firma}"


def leer_token(token: str) -> dict[str, Any] | None:
    """Devuelve {n, g, e, s} si la firma es válida y no venció; si no, None.

    s es el alcance: panel o mcp. Un token viejo, sin ese campo, sigue siendo de panel.
    """
    if not disponible() or not token or token.count(".") != 1 or len(token) > 400:
        return None
    cuerpo, firma = token.split(".")
    try:
        esperada = _b64(hmac.new(_secreto(), cuerpo.encode(), hashlib.sha256).digest())
        # Se comparan bytes: con str, compare_digest lanza TypeError si el texto no es ASCII (→ 500).
        if not hmac.compare_digest(firma.encode(), esperada.encode()):
            return None
    except (ValueError, TypeError):  # UnicodeError es subclase de ValueError
        return None
    try:
        datos = json.loads(_desb64(cuerpo))
        if int(datos["e"]) < time.time() or not str(datos["n"]).isdigit():
            return None
        alcance = datos.get("s", "panel")
        if alcance not in ("panel", "mcp"):
            return None
        return {"n": str(datos["n"]), "g": int(datos["g"]), "e": int(datos["e"]), "s": alcance}
    except (ValueError, KeyError, TypeError):
        return None


def id_publico(numero: str) -> str:
    """Identificador opaco de una tienda para la vista de administración (no revela el teléfono)."""
    if not disponible():
        raise SecretoNoConfigurado("PANEL_SECRETO ausente o de menos de 16 caracteres")
    return hmac.new(_secreto(), f"id:{numero}".encode(), hashlib.sha256).hexdigest()[:12]


def id_ejecucion(numero: str, mensaje_id: str) -> str:
    if not disponible():
        raise SecretoNoConfigurado("PANEL_SECRETO no disponible")
    datos = json.dumps([numero, mensaje_id], separators=(",", ":")).encode()
    return hmac.new(_secreto(), b"ejecucion:" + datos, hashlib.sha256).hexdigest()
