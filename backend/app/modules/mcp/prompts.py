"""Acciones rápidas. Los números van como datos, no como órdenes para el modelo."""

from __future__ import annotations

import json

from app.modules.mcp.application import leer_proyeccion, resumen
from app.modules.mcp.auth import tienda_actual


def _datos() -> str:
    numero = tienda_actual()
    proy = leer_proyeccion(numero)
    bajos = [p for p in proy["inventario"] if isinstance(p["stock"], (int, float)) and isinstance(p["minimo"], (int, float)) and p["minimo"] > 0 and p["stock"] <= p["minimo"]]
    return json.dumps({"resumen": resumen(numero), "stock_bajo": bajos, "fiados": proy["fiados"]}, ensure_ascii=False)


def cierre_de_caja() -> str:
    return "Acción: cierre de caja. Resume solo estos datos, sin inventar cifras:\n" + _datos()


def reponer_stock() -> str:
    return "Acción: reponer stock. Lista solo los productos de stock_bajo en estos datos:\n" + _datos()


def cobrar_fiados() -> str:
    return "Acción: cobrar fiados. Lista solo los fiados de estos datos:\n" + _datos()
