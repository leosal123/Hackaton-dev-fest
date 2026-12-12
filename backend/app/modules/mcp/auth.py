"""Bearer por tienda. La firma se comprueba antes de leer el almacén."""

from __future__ import annotations

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError

from app import config
from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio

_TOKEN_REDACTADO = "".join(("reda", "cted"))


class VerificadorTienda:
    async def verify_token(self, token: str) -> AccessToken | None:
        datos = acceso.leer_token(token)
        if not datos or datos["s"] != "mcp":
            return None
        est = negocio.leer(datos["n"])
        if est is None or int(est.get("mcp_gen", 0)) != datos["g"]:
            return None
        return AccessToken(token=_TOKEN_REDACTADO, client_id=datos["n"], scopes=["mcp"], expires_at=datos["e"], subject=datos["n"])


def tienda_actual() -> str:
    token = get_access_token()
    numero = token.subject if token and "mcp" in token.scopes else None
    if not numero or not str(numero).isdigit():
        raise ToolError("no autenticado")
    return str(numero)


def transporte_permitido(host: str | None, origin: str | None) -> bool:
    ajustes = config.ajustes()
    hosts = [h.strip() for h in ajustes.mcp_allowed_hosts.split(",") if h.strip()]
    origenes = [o.strip() for o in ajustes.mcp_allowed_origins.split(",") if o.strip()]
    if not host or not _coincide(host, hosts):
        return False
    return not origin or _coincide(origin, origenes)


def _coincide(valor: str, permitidos: list[str]) -> bool:
    for permitido in permitidos:
        if valor == permitido or (permitido.endswith(":*") and valor.startswith(permitido[:-1])):
            return True
    return False


verificador: TokenVerifier = VerificadorTienda()
