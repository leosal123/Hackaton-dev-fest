"""API pública del módulo MCP: auth de tienda, escrituras validadas y funciones custom."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import secrets
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from app.modules.agentes.application import validar
from app.modules.mcp.auth import tienda_actual
from app.modules.mcp.auth import transporte_permitido as transporte_permitido
from app.modules.mcp.constructor import desde_gemini
from app.modules.mcp.funciones.interprete import MAX_FILAS, EjecucionRechazada, ejecutar
from app.modules.mcp.funciones.repositorio import (
    TopeFunciones,
    activas,
    cambiar_estado,
    devolver_cupo,
    guardar_propuesta,
    por_slug,
    proyeccion,
    proyectar_fuente,
    reservar_cupo,
)
from app.modules.mcp.funciones.spec import slug_de, validar_spec
from app.modules.negocio import application as negocio

HERRAMIENTAS_FIJAS = {
    "ver_inventario", "ver_kpis_hoy", "ver_fiados", "ver_movimientos", "resumen_del_dia",
    "registrar_venta", "registrar_gasto", "registrar_abono", "ajustar_stock", "proponer_funcion",
}
_CLAVE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
_log = logging.getLogger(__name__)
Notificador = Callable[[str, str, list[tuple[str, str]]], Awaitable[bool]]
Constructor = Callable[[str], Awaitable[dict[str, Any]]]
_notificar: Notificador | None = None
_constructor: Constructor = desde_gemini
_servidor: Any = None
_CONSTRUCTOR_TIMEOUT = 15


class _Llamada:
    def __init__(self, name: str, args: dict[str, Any]) -> None:
        self.name = name
        self.args = args


class _Rechazo(Exception):
    pass


def configurar_notificador(fn: Notificador) -> None:
    global _notificar
    _notificar = fn


def usar_constructor(fn: Constructor) -> None:
    global _constructor
    _constructor = fn


def obtener_servidor() -> Any:
    global _servidor
    if _servidor is None:
        from app.modules.mcp.servidor import construir

        _servidor = construir()
    return _servidor


class TransporteHTTP:
    """Transporte stateless con una instancia nueva por ciclo de vida."""

    def __init__(self) -> None:
        self._app: Any = None

    @asynccontextmanager
    async def vida(self) -> AsyncIterator[None]:
        from mcp.server.transport_security import TransportSecuritySettings
        from starlette.middleware.body_limit import RequestBodyLimitMiddleware

        from app.modules.mcp.servidor import construir

        servidor = construir()

        aplicacion = servidor.streamable_http_app(
            streamable_http_path="/",
            json_response=True,
            stateless_http=True,
            transport_security=TransportSecuritySettings(
                enable_dns_rebinding_protection=False,
            ),
        )

        async with servidor.session_manager.run():
            self._app = RequestBodyLimitMiddleware(aplicacion, max_body_size=1024 * 1024)

            try:
                yield
            finally:
                self._app = None

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        aplicacion = self._app

        if aplicacion is None:
            respuesta = JSONResponse(
                {"error": "mcp_no_disponible"},
                status_code=503,
            )
            await respuesta(scope, receive, send)
            return

        await aplicacion(scope, receive, send)


def leer_proyeccion(numero: str) -> dict[str, Any]:
    est = _estado(numero)
    return proyeccion(est)


def kpis(numero: str) -> dict[str, float]:
    return negocio.kpis_hoy(_estado(numero))


def resumen(numero: str) -> str:
    return negocio.resumen(_estado(numero))


def escribir(numero: str, clave: str, herramienta: str, args: dict[str, Any]) -> str:
    if not _CLAVE.fullmatch(clave):
        raise ToolError("idempotency_key inválida")
    if negocio.leer(numero) is None:
        raise ToolError("Tienda no encontrada")

    def aplicar(est: dict[str, Any]) -> None:
        resultado = validar([_Llamada(herramienta, args)], negocio.contexto_para_ia(est)[0])
        if resultado["descartadas"] or len(resultado["operaciones"]) != 1:
            detalle = resultado["descartadas"][0] if resultado["descartadas"] else "operación rechazada"
            raise _Rechazo(str(detalle))
        op = resultado["operaciones"][0]
        _rechazar_si_no_cabe(est, op)
        try:
            negocio.ejecutar_comando(est, clave, op, origen="mcp")
        except (negocio.ComandoDuplicado, negocio.ClaveReutilizada, negocio.RecursoInexistente, negocio.ComandoSinEfecto) as e:
            raise _Rechazo(_mensaje_comando(e)) from None

    try:
        negocio.transaccion(numero, aplicar)
    except _Rechazo as e:
        raise ToolError(str(e)) from None
    return resumen(numero)


def herramientas_custom() -> list[dict[str, Any]]:
    try:
        numero = tienda_actual()
    except ToolError:
        return []
    est = negocio.leer(numero)
    if est is None:
        return []
    return [
        {"nombre": f["slug"], "descripcion": f["descripcion"], "esquema": f["input_schema"]}
        for f in activas(est)
    ]


def esquema_custom(nombre: str) -> dict[str, Any] | None:
    try:
        numero = tienda_actual()
    except ToolError:
        return None
    est = negocio.leer(numero)
    fun = por_slug(est, nombre) if est else None
    return fun["input_schema"] if fun else None


def revision_actual() -> int:
    try:
        numero = tienda_actual()
    except ToolError:
        return 0
    est = negocio.leer(numero)
    return int(est.get("funciones_rev", 0)) if est else 0


async def proponer(numero: str, descripcion: str) -> str:
    texto = descripcion.strip()
    if not texto or len(texto) > 500:
        raise ToolError("La descripción debe tener entre 1 y 500 caracteres.")
    if negocio.leer(numero) is None:
        raise ToolError("Tienda no encontrada")

    try:
        dia_reserva = negocio.transaccion(numero, reservar_cupo)
    except TopeFunciones as e:
        raise ToolError(str(e)) from None

    guardada = False
    try:
        try:
            spec = await asyncio.wait_for(_constructor(texto), timeout=_CONSTRUCTOR_TIMEOUT)
        except Exception:
            raise ToolError("No pude armar una función válida.") from None
        error = validar_spec(spec)
        if error:
            raise ToolError(error)
        slug = slug_de(spec["nombre"])
        if not slug or slug in HERRAMIENTAS_FIJAS:
            raise ToolError("Ese nombre no está disponible.")
        funcion_id = secrets.token_hex(4)
        negocio.transaccion(numero, lambda est: guardar_propuesta(est, spec, slug, funcion_id))
        guardada = True
    except TopeFunciones as e:
        raise ToolError(str(e)) from None
    finally:
        if not guardada:
            negocio.transaccion(numero, lambda est: devolver_cupo(est, dia_reserva))

    resultado = f"Quedó como propuesta. El dueño tiene que aprobarla antes de usarla. Id: {funcion_id}"
    if _notificar is not None:
        pasos = ", ".join(str(paso.get("primitiva", "")) for paso in spec["plan"])
        try:
            entregada = await _notificar(
                numero,
                f"¿Apruebas la función {spec['nombre']}?\n{spec['descripcion']}\nPasos: {pasos}",
                [(f"fn:ok:{funcion_id}", "Aprobar"), (f"fn:no:{funcion_id}", "Rechazar")],
            )
        except Exception:
            _log.warning("No se pudo confirmar el envío de la propuesta MCP %s", funcion_id)
            entregada = False
        if not entregada:
            resultado += ". No se pudo confirmar el aviso de aprobación por WhatsApp."
    return resultado


def resolver_aprobacion(numero: str, funcion_id: str, aprobar: bool) -> str:
    if not re.fullmatch(r"[0-9a-f]{8}", funcion_id):
        return "Esa función ya no está pendiente."

    def aplicar(est: dict[str, Any]) -> str:
        return cambiar_estado(est, funcion_id, "activa" if aprobar else "archivada")

    return negocio.transaccion(numero, aplicar)


def invocar_custom(numero: str, nombre: str, argumentos: dict[str, Any] | None) -> str:
    est = negocio.leer(numero)
    fun = por_slug(est, nombre) if est is not None else None
    if fun is None:
        raise ToolError("Función no disponible")
    spec = {k: fun[k] for k in ("nombre", "descripcion", "input_schema", "plan")}
    try:
        filas = ejecutar(spec, lambda fuente: proyectar_fuente(est or {}, fuente, max_filas=MAX_FILAS), argumentos)
    except EjecucionRechazada as e:
        raise ToolError(str(e)) from None
    return json.dumps(filas, ensure_ascii=False)


def _estado(numero: str) -> dict[str, Any]:
    est = negocio.leer(numero)
    if est is None:
        raise ToolError("Tienda no encontrada")
    return est


def _rechazar_si_no_cabe(est: dict[str, Any], op: dict[str, Any]) -> None:
    if op["tipo"] == "venta":
        producto = est["inventario"].get(op["producto"])
        if not producto or op["cantidad"] > producto["stock"]:
            raise _Rechazo("stock insuficiente")
    if op["tipo"] == "abono" and op["monto"] > est["fiados"].get(op["cliente"], 0):
        raise _Rechazo("el abono supera la deuda")


def _mensaje_comando(error: Exception) -> str:
    if isinstance(error, negocio.ComandoDuplicado):
        return "esa idempotency_key ya fue aplicada"
    if isinstance(error, negocio.ClaveReutilizada):
        return "esa idempotency_key ya se usó con otros datos"
    if isinstance(error, negocio.RecursoInexistente):
        return str(error) or "recurso inexistente"
    return "la operación no tuvo efecto"
