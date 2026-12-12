"""Lecturas de la tienda del token. Usan leer(), sin transacción."""

from __future__ import annotations

import json

from app.modules.mcp.application import kpis, leer_proyeccion, resumen
from app.modules.mcp.auth import tienda_actual


def ver_inventario() -> str:
    return json.dumps(leer_proyeccion(tienda_actual())["inventario"], ensure_ascii=False)


def ver_kpis_hoy() -> str:
    return json.dumps(kpis(tienda_actual()), ensure_ascii=False)


def ver_fiados() -> str:
    return json.dumps(leer_proyeccion(tienda_actual())["fiados"], ensure_ascii=False)


def ver_movimientos() -> str:
    return json.dumps(leer_proyeccion(tienda_actual())["movimientos"][:30], ensure_ascii=False)


def resumen_del_dia() -> str:
    return resumen(tienda_actual())
