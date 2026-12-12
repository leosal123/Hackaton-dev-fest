from __future__ import annotations

from datetime import datetime
from typing import Any, TypedDict

from app.shared.reloj import ZONA, ahora_ms

LIMITE_MOVIMIENTOS_GUARDADOS = 200


class Acumulado(TypedDict):
    dia: str
    parcial: bool
    movimientos: int
    contado: int
    credito: int
    gastos: int
    margen: int
    unidades: dict[str, int]


def _dia(ts: int) -> str:
    return datetime.fromtimestamp(ts / 1000, ZONA).date().isoformat()


def _acumulado(dia: str = "", parcial: bool = False) -> Acumulado:
    return {"dia": dia, "parcial": parcial, "movimientos": 0, "contado": 0,
            "credito": 0, "gastos": 0, "margen": 0, "unidades": {}}


def _acumulado_heredado(movimientos: list[dict[str, Any]]) -> Acumulado:
    if len(movimientos) >= LIMITE_MOVIMIENTOS_GUARDADOS:
        return _acumulado(_dia(movimientos[-1]["ts"]), parcial=True)
    return _acumulado()


def completar_acumulado(est: dict[str, Any]) -> None:
    if "movimientos_descartados" not in est:
        est["movimientos_descartados"] = _acumulado_heredado(est["movimientos"])


def _sumar(acumulado: Acumulado, mov: dict[str, Any]) -> None:
    acumulado["movimientos"] += 1
    tipo = mov["tipo"]
    monto = round((mov.get("monto") or 0) * 100)
    if tipo in ("venta", "fiado"):
        if tipo == "venta":
            acumulado["contado"] += monto
        else:
            acumulado["credito"] += monto
        acumulado["margen"] += round((mov.get("margen") or 0) * 100)
        producto = mov.get("producto")
        if producto:
            unidades = acumulado["unidades"]
            unidades[producto] = unidades.get(producto, 0) + (mov.get("cantidad") or 0)
    elif tipo in ("gasto", "compra"):
        acumulado["gastos"] += monto


def conservar_movimiento(est: dict[str, Any], mov: dict[str, Any]) -> None:
    completar_acumulado(est)
    movimientos = est["movimientos"]
    movimientos.insert(0, mov)
    if len(movimientos) <= LIMITE_MOVIMIENTOS_GUARDADOS:
        return

    dia = _dia(mov["ts"])
    descartados = est["movimientos_descartados"]
    if descartados["dia"] != dia:
        descartados = est["movimientos_descartados"] = _acumulado(dia)
    for anterior in movimientos[LIMITE_MOVIMIENTOS_GUARDADOS:]:
        if _dia(anterior["ts"]) == dia:
            _sumar(descartados, anterior)
    del movimientos[LIMITE_MOVIMIENTOS_GUARDADOS:]


def resumen_diario(est: dict[str, Any], ahora: int | None = None) -> Acumulado:
    dia = _dia(ahora_ms() if ahora is None else ahora)
    descartados = est.get("movimientos_descartados") or _acumulado_heredado(est["movimientos"])
    hoy = _acumulado(dia)
    for mov in est["movimientos"]:
        if _dia(mov["ts"]) == dia:
            _sumar(hoy, mov)

    if descartados["dia"] == dia:
        hoy["parcial"] = descartados["parcial"]
        hoy["movimientos"] += descartados["movimientos"]
        hoy["contado"] += descartados["contado"]
        hoy["credito"] += descartados["credito"]
        hoy["gastos"] += descartados["gastos"]
        hoy["margen"] += descartados["margen"]
        for producto, cantidad in descartados["unidades"].items():
            hoy["unidades"][producto] = hoy["unidades"].get(producto, 0) + cantidad
    return hoy
