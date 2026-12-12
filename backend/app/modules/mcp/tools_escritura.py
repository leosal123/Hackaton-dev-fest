"""Escrituras fijas. validar y la idempotencia corren dentro de la misma transacción."""

from __future__ import annotations

from app.modules.mcp.application import escribir, proponer
from app.modules.mcp.auth import tienda_actual


def registrar_venta(producto: str, cantidad: int, idempotency_key: str) -> str:
    return escribir(tienda_actual(), idempotency_key, "registrar_venta", {"producto": producto, "cantidad": cantidad})


def registrar_gasto(concepto: str, monto: float, idempotency_key: str) -> str:
    return escribir(tienda_actual(), idempotency_key, "registrar_gasto", {"concepto": concepto, "monto": monto})


def registrar_abono(cliente: str, monto: float, idempotency_key: str) -> str:
    return escribir(tienda_actual(), idempotency_key, "registrar_abono", {"cliente": cliente, "monto": monto})


def ajustar_stock(producto: str, cantidad_contada: int, idempotency_key: str) -> str:
    return escribir(tienda_actual(), idempotency_key, "ajustar_stock", {"producto": producto, "cantidad_contada": cantidad_contada})


async def proponer_funcion(descripcion: str) -> str:
    return await proponer(tienda_actual(), descripcion)
