"""
Panel en vivo (solo lectura).

Dos formas de entrar:
  · Dueño de una tienda: enlace personal con token firmado (cabecera X-Panel-Token). Ve solo su tienda.
  · Equipo o jurado: código PANEL_CLAVE (cabecera X-Panel-Clave). Ve todas las tiendas.

En producción esto lo cubriría Firebase Auth; para la demo basta y no exige crear cuentas.
"""

from __future__ import annotations

import asyncio
import hmac
import re
import threading
import time
from collections import deque
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import StreamingResponse

from app import config
from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio
from app.modules.panel.domain import contratos
from app.modules.trazas import application as trazas
from app.shared.reloj import ahora_ms

router = APIRouter()

# Fallos de autenticación (nunca aciertos): por IP del cliente y un techo global alto contra ataques repartidos.
LIMITE_FALLOS_IP = 20       # por IP y minuto
LIMITE_FALLOS_GLOBAL = 300  # en total por minuto (solo cuenta fallos; un acierto nunca se bloquea)
_fallos_ip: dict[str, deque[float]] = {}
_fallos_global: deque[float] = deque()
_candado_fallos = threading.Lock()
_cache: dict[str, tuple[float, Any]] = {}


def _cacheado(clave: str, ttl: float, fn: Any) -> Any:
    """Cache corto en memoria: muchas personas mirando el panel = una sola lectura a Firestore."""
    ahora = time.monotonic()
    hit = _cache.get(clave)
    if hit and ahora - hit[0] < ttl:
        return hit[1]
    datos = fn()
    if len(_cache) > 300:
        _cache.clear()
    _cache[clave] = (ahora, datos)
    return datos


def _numero_panel() -> str:
    explicito = config.ajustes().panel_numero.strip().lstrip("+")
    if explicito:
        return explicito
    permitidos = [n.strip().lstrip("+") for n in config.ajustes().whatsapp_allowed_numbers.split(",") if n.strip()]
    return permitidos[0] if permitidos else ""


def _ip_cliente(request: Request) -> str:
    """IP del cliente: ÚLTIMO valor de X-Forwarded-For (lo añade el balanceador de Google en Cloud Run;
    los anteriores los puede inventar el cliente) o, si no hay, la conexión directa."""
    xff = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()[:64]
    if xff:
        return xff
    return request.client.host if request.client else "desconocida"


def _registrar_fallo(ip: str) -> None:
    """Cuenta un intento fallido; lanza 429 si esa IP (o el total) pasó el límite del último minuto."""
    ahora = time.monotonic()
    with _candado_fallos:
        while _fallos_global and ahora - _fallos_global[0] > 60:
            _fallos_global.popleft()
        for k in [k for k, q in _fallos_ip.items() if not q or ahora - q[-1] > 60]:  # limpia IPs inactivas
            del _fallos_ip[k]
        q = _fallos_ip.setdefault(ip, deque())
        while q and ahora - q[0] > 60:
            q.popleft()
        if len(q) >= LIMITE_FALLOS_IP or len(_fallos_global) >= LIMITE_FALLOS_GLOBAL:
            raise HTTPException(429, "Demasiados intentos. Espera un minuto.")
        q.append(ahora)
        _fallos_global.append(ahora)


def _autenticar(request: Request, clave: str | None, token: str | None) -> tuple[str, dict[str, Any] | None]:
    """("admin", None) si la clave del equipo es válida; ("dueno", {n, g, e}) si el token firmado lo es.

    Primero se valida: un acierto nunca se bloquea (así un atacante no deja fuera a los jurados).
    Solo los fallos cuentan para el límite, por IP del cliente.
    """
    admin = config.ajustes().panel_clave.get_secret_value().strip()
    if not admin and not acceso.disponible():
        raise HTTPException(404, "No disponible")
    if token:
        datos = acceso.leer_token(token)
        if datos and datos.get("s", "panel") == "panel":
            return "dueno", datos
    if clave and admin and hmac.compare_digest(clave.encode(), admin.encode()):
        return "admin", None
    _registrar_fallo(_ip_cliente(request))
    raise HTTPException(401, "Acceso no válido")


def _vista_tienda(numero: str, est: dict[str, Any], modo: str) -> dict[str, Any]:
    perfil = est["perfil"]
    ahora = ahora_ms()
    return {
        "vacio": False, "modo": modo, "id": acceso.id_publico(numero), "simulada": bool(est.get("demo")),
        "perfil": {"etapa": perfil.get("etapa"), "rubro": perfil.get("rubro"),
                   "rubro_nombre": negocio.NOMBRE_RUBRO.get(perfil.get("rubro") or ""), "nombre": perfil.get("nombre")},
        "telefono": negocio.enmascarar(numero),
        "inventario": est["inventario"], "fiados": est["fiados"],
        "movimientos": est["movimientos"][:contratos.LIMITE_HISTORIAL], "alertas": est["alertas"][:10],
        "kpis": negocio.kpis_hoy(est, ahora),
        "chat": list(reversed(est["chat"][:30])), "traza": est["traza"][:5],
        "ahora": ahora,
    }


def _exigir_secreto() -> None:
    if not acceso.disponible():
        raise HTTPException(503, "Falta configurar PANEL_SECRETO (mínimo 16 caracteres) en el backend.")


def _numero_admin(tienda: str | None) -> str:
    if not tienda:
        return _numero_panel()
    lista = _cacheado("lista", 4, negocio.listar)
    numero = next((n for n, _ in lista if hmac.compare_digest(acceso.id_publico(n).encode(), tienda[:20].encode())), "")
    if not numero:
        raise HTTPException(404, "Tienda no encontrada")
    return numero


def _invalidar(numero: str) -> None:
    _cache.pop(f"t:{numero}", None)
    _cache.pop("lista", None)


def _sin_cache(respuesta: Any) -> Any:
    from fastapi.responses import JSONResponse

    return JSONResponse(respuesta, headers={"Cache-Control": "no-store"})


@router.get("/api/panel", response_model=contratos.PanelRespuesta)
def panel(request: Request, tienda: str | None = None, x_panel_clave: str | None = Header(None),
          x_panel_token: str | None = Header(None)) -> Any:
    modo, tok = _autenticar(request, x_panel_clave, x_panel_token)
    _exigir_secreto()
    if modo == "dueno" and tok:
        numero = tok["n"]
        est = _cacheado(f"t:{numero}", 1.5, lambda: negocio.leer(numero))
        if est is None or est.get("panel_gen", 0) != tok["g"]:  # enlace revocado con «panel nuevo»
            raise HTTPException(401, "Enlace vencido o revocado")
        return _sin_cache(_vista_tienda(numero, est, "dueno"))
    numero = _numero_admin(tienda)
    est = _cacheado(f"t:{numero}", 1.5, lambda: negocio.leer(numero)) if numero else None
    return _sin_cache({"vacio": True} if est is None else _vista_tienda(numero, est, "admin"))


@router.get("/api/tiendas", response_model=contratos.TiendasRespuesta)
def tiendas(request: Request, x_panel_clave: str | None = Header(None)) -> Any:
    """Vista de todas las tiendas para el equipo o el jurado (solo con la clave del equipo)."""

    _autenticar(request, x_panel_clave, None)
    _exigir_secreto()
    lista = _cacheado("lista", 4, negocio.listar)
    ahora = ahora_ms()
    fichas = sorted((negocio.ficha(n, e, acceso.id_publico(n), ahora) for n, e in lista), key=lambda f: f["ultima"], reverse=True)
    return _sin_cache({
        "tiendas": fichas,
        "totales": {"tiendas": len(fichas), "simuladas": sum(1 for f in fichas if f["simulada"]),
                    "ventas_hoy": round(sum(f["kpis"]["ventas"] for f in fichas), 2),
                    "ventas_hoy_parciales": any(f["kpis"]["parcial"] for f in fichas),
                    "movimientos": sum(f["movimientos"] for f in fichas)},
        "config": {"registro_abierto": config.ajustes().registro_abierto == "1",
                   "cuota_dia": int(config.ajustes().cuota_dia or 150),
                   "max_tiendas": int(config.ajustes().max_tiendas or 50)},
        "ahora": ahora})


def _sesion(request: Request, x_panel_clave: str | None = Header(None), x_panel_token: str | None = Header(None)) -> tuple[str, dict[str, Any] | None]:
    return _autenticar(request, x_panel_clave, x_panel_token)


RESPUESTAS_COMANDO = {
    401: {"model": contratos.ErrorRespuesta, "description": "Credenciales ausentes, inválidas o enlace revocado"},
    404: {"model": contratos.ErrorRespuesta, "description": "Tienda, producto o cliente inexistente"},
    409: {"model": contratos.ErrorRespuesta, "description": "La idempotency_key ya se aplicó"},
    429: {"model": contratos.ErrorRespuesta, "description": "Demasiados intentos fallidos"},
}


@router.post("/api/panel/comandos", response_model=contratos.PanelTienda, responses=RESPUESTAS_COMANDO)
def comandos(comando: contratos.Comando, tienda: str | None = None,
             sesion: tuple[str, dict[str, Any] | None] = Depends(_sesion)) -> Any:
    _exigir_secreto()
    modo, tok = sesion
    numero = tok["n"] if modo == "dueno" and tok else _numero_admin(tienda)
    if not numero or negocio.leer(numero) is None:
        raise HTTPException(401 if modo == "dueno" else 404, "Enlace vencido o revocado" if modo == "dueno" else "Tienda no encontrada")

    def aplicar(est: dict[str, Any]) -> dict[str, Any]:
        if modo == "dueno" and tok and est.get("panel_gen", 0) != tok["g"]:
            raise HTTPException(401, "Enlace vencido o revocado")
        try:
            negocio.ejecutar_comando(est, comando.idempotency_key, comando.a_operacion())
        except negocio.ComandoDuplicado:
            raise HTTPException(409, "Comando ya aplicado") from None
        except negocio.ClaveReutilizada:
            raise RequestValidationError([{"type": "idempotency_key_reutilizada", "loc": ("body", "idempotency_key"),
                                           "msg": "La idempotency_key ya se usó con otro cuerpo", "input": comando.idempotency_key}]) from None
        except negocio.RecursoInexistente as e:
            raise HTTPException(404, str(e)) from None
        except negocio.ComandoSinEfecto:
            raise HTTPException(422, "El comando no tuvo efecto") from None
        return est

    est = negocio.transaccion(numero, aplicar)
    _invalidar(numero)
    return _sin_cache(_vista_tienda(numero, est, modo))


@router.get("/api/panel/eventos", response_class=StreamingResponse,
            responses={200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}}, 400: {}, 401: {}, 404: {}, 429: {}})
async def eventos(request: Request, tienda: str | None = None, x_panel_clave: str | None = Header(None),
                  x_panel_token: str | None = Header(None), last_event_id: str | None = Header(None)) -> StreamingResponse:
    modo, tok = _autenticar(request, x_panel_clave, x_panel_token)
    _exigir_secreto()
    if modo == "dueno" and tok:
        numero = tok["n"]
        est = await asyncio.to_thread(negocio.leer, numero)
        if est is None or est.get("panel_gen", 0) != tok["g"]:
            raise HTTPException(401, "Enlace vencido o revocado")
        if tienda is not None and tienda != acceso.id_publico(numero):
            raise HTTPException(404, "Tienda no encontrada")
    else:
        if not tienda:
            raise HTTPException(400, "Selecciona una tienda")
        numero = await asyncio.to_thread(_numero_admin, tienda)
        if not numero or await asyncio.to_thread(negocio.leer, numero) is None:
            raise HTTPException(404, "Tienda no encontrada")
    publica = acceso.id_publico(numero)
    if last_event_id is not None:
        if not re.fullmatch(r"[0-9]{1,18}", last_event_id):
            raise HTTPException(400, "Last-Event-ID invalido")
        cursor = int(last_event_id)
    else:
        cursor = await asyncio.to_thread(trazas.desde_ultimas, publica, 20)

    async def vigente() -> bool:
        if await request.is_disconnected() or not acceso.disponible() or acceso.id_publico(numero) != publica:
            return False
        if modo == "dueno":
            actual = acceso.leer_token(x_panel_token or "")
            if actual is None or actual != tok:
                return False
            est = await asyncio.to_thread(negocio.leer, numero)
            return est is not None and est.get("panel_gen", 0) == actual["g"]
        clave = config.ajustes().panel_clave.get_secret_value().strip()
        return bool(clave and hmac.compare_digest((x_panel_clave or "").encode(), clave.encode()))

    return StreamingResponse(trazas.transmitir(publica, cursor, vigente), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"})
