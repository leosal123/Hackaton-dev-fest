"""Primitivas puras de solo lectura. No tocan el almacén."""

from __future__ import annotations

from typing import Any

from app.modules.mcp.funciones.spec import CAMPOS


class EjecucionRechazada(Exception):
    pass


def _numero(valor: Any) -> float | None:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    return float(valor)


def _clave_orden(valor: Any) -> tuple[int, Any]:
    if valor is None:
        return (0, "")
    if isinstance(valor, bool):
        return (1, str(valor))
    if isinstance(valor, (int, float)):
        return (2, valor)
    return (3, str(valor))


def filtrar(filas: list[dict[str, Any]], args: dict[str, Any]) -> list[dict[str, Any]]:
    campo, op, valor = args["campo"], args["op"], args["valor"]
    if campo not in CAMPOS or op not in ("eq", "ne", "gt", "lt", "gte", "lte", "contiene"):
        raise EjecucionRechazada("filtro inválido")

    def coincide(fila: dict[str, Any]) -> bool:
        actual = fila.get(campo)
        if op == "eq":
            return actual == valor
        if op == "ne":
            return actual != valor
        if op == "contiene":
            return isinstance(actual, str) and isinstance(valor, str) and valor.lower() in actual.lower()
        izquierda, derecha = _numero(actual), _numero(valor)
        if izquierda is None or derecha is None:
            return False
        return {">": izquierda > derecha, "<": izquierda < derecha, ">=": izquierda >= derecha, "<=": izquierda <= derecha}[
            {"gt": ">", "lt": "<", "gte": ">=", "lte": "<="}[op]
        ]

    return [fila for fila in filas if coincide(fila)]


def ordenar(filas: list[dict[str, Any]], args: dict[str, Any]) -> list[dict[str, Any]]:
    if args["campo"] not in CAMPOS or args.get("direccion", "asc") not in ("asc", "desc"):
        raise EjecucionRechazada("orden inválido")
    return sorted(filas, key=lambda fila: _clave_orden(fila.get(args["campo"])), reverse=args.get("direccion") == "desc")


def agrupar(filas: list[dict[str, Any]], args: dict[str, Any]) -> list[dict[str, Any]]:
    if args["campo"] not in CAMPOS:
        raise EjecucionRechazada("agrupación inválida")
    grupos: dict[str, int] = {}
    for fila in filas:
        grupos[str(fila.get(args["campo"], ""))] = grupos.get(str(fila.get(args["campo"], "")), 0) + 1
    return [{"grupo": clave, "cantidad": n} for clave, n in grupos.items()]


def sumar(filas: list[dict[str, Any]], args: dict[str, Any]) -> list[dict[str, Any]]:
    if args["campo"] not in CAMPOS:
        raise EjecucionRechazada("suma inválida")
    total = 0.0
    for fila in filas:
        numero = _numero(fila.get(args["campo"]))
        if numero is not None:
            total += numero
    return [{"total": round(total, 2)}]


def contar(filas: list[dict[str, Any]], args: dict[str, Any]) -> list[dict[str, Any]]:
    if set(args) - {"fuente"}:
        raise EjecucionRechazada("conteo inválido")
    return [{"cantidad": len(filas)}]


def top_n(filas: list[dict[str, Any]], args: dict[str, Any]) -> list[dict[str, Any]]:
    n = args["n"]
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 50:
        raise EjecucionRechazada("top_n inválido")
    return filas[:n]


def proyectar(filas: list[dict[str, Any]], args: dict[str, Any]) -> list[dict[str, Any]]:
    campos = args["campos"]
    if not isinstance(campos, list) or not campos or any(c not in CAMPOS for c in campos):
        raise EjecucionRechazada("proyección inválida")
    return [{campo: fila.get(campo) for campo in campos} for fila in filas]


OPERACIONES = {
    "filtrar": filtrar,
    "ordenar": ordenar,
    "agrupar": agrupar,
    "sumar": sumar,
    "contar": contar,
    "top_n": top_n,
    "proyectar": proyectar,
}
