from __future__ import annotations

PRIMARIO = "gemini-3.8-flash"
DEEPSEEK = "deepseek-v4.1-flash"
OPENCODE_URL = "https://opencode.ai/inference/go/openai/v1"
SESION_OPENCODE = "gemmype-respaldo"
TOPE_S = 18

_SILENCIOS = ("Timeout", "Connect", "Network", "RemoteProtocol", "APIError", "APIStatus", "RateLimit", "Authentication")
_ERRORES_PROVEEDOR = frozenset({
    "ClientError", "ServerError", "APIError", "APIStatusError", "APIConnectionError",
    "APITimeoutError", "RateLimitError", "AuthenticationError", "PermissionDeniedError",
    "InternalServerError", "JSONDecodeError",
})


def sin_respuesta(error: BaseException) -> bool:
    if isinstance(error, (KeyboardInterrupt, SystemExit)):
        return False
    if isinstance(error, (TimeoutError, ConnectionError)):
        return True
    if type(error).__name__ in _ERRORES_PROVEEDOR or any(parte in type(error).__name__ for parte in _SILENCIOS):
        return True
    codigo = getattr(error, "code", None)
    if not isinstance(codigo, int):
        codigo = getattr(error, "status_code", None)
    return isinstance(codigo, int) and codigo >= 400


def respuesta_vacia(respuesta: object) -> bool:
    contenido = getattr(respuesta, "content", None)
    partes = getattr(contenido, "parts", None) or []
    for parte in partes:
        if (getattr(parte, "text", None) or "").strip():
            return False
        if getattr(parte, "function_call", None):
            return False
    return True
