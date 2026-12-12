from __future__ import annotations

import asyncio
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2 import id_token


def verificar(token: str, audiencia: str) -> dict[str, Any]:
    return id_token.verify_oauth2_token(token, Request(), audience=audiencia)


async def autorizado(cabecera: str, audiencia: str, cuenta: str) -> bool:
    prefijo, _, token = cabecera.partition(" ")
    if prefijo.lower() != "bearer" or not token or len(token) > 8192 or " " in token:
        return False
    datos = await asyncio.to_thread(verificar, token, audiencia)
    return (
        datos.get("aud") == audiencia
        and datos.get("iss") in ("accounts.google.com", "https://accounts.google.com")
        and datos.get("email") == cuenta
        and datos.get("email_verified") is True
    )
