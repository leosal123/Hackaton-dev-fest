"""Ejecuta un plan ya validado sobre una proyección. El reloj se mira entre pasos."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from app.modules.mcp.funciones.primitivas import OPERACIONES, EjecucionRechazada
from app.modules.mcp.funciones.spec import FUENTES, validar_spec

MAX_FILAS = 500
MAX_MS = 1000


def ejecutar(
    spec: dict[str, Any],
    datos: dict[str, list[dict[str, Any]]],
    argumentos: dict[str, Any] | None = None,
    ahora: Callable[[], float] = time.monotonic,
) -> list[dict[str, Any]]:
    error = validar_spec(spec)
    if error:
        raise EjecucionRechazada(error)
    argumentos = argumentos or {}
    _exigir_argumentos(spec["input_schema"], argumentos)
    if set(datos) != set(FUENTES) or any(not isinstance(filas, list) for filas in datos.values()):
        raise EjecucionRechazada("proyección inválida")
    inicio = ahora()
    filas: list[dict[str, Any]] = []
    for paso in spec["plan"]:
        if (ahora() - inicio) * 1000 > MAX_MS:
            raise EjecucionRechazada("tiempo excedido")
        args = _sustituir(paso["args"], argumentos)
        if "fuente" in args:
            origen = datos[args["fuente"]]
            if len(origen) > MAX_FILAS:
                raise EjecucionRechazada("límite de filas excedido")
            filas = [dict(fila) for fila in origen]
        elif len(filas) > MAX_FILAS:
            raise EjecucionRechazada("límite de filas excedido")
        operacion = OPERACIONES.get(paso["primitiva"])
        if operacion is None:
            raise EjecucionRechazada("primitiva desconocida o de escritura")
        filas = operacion(filas, args)
        if len(filas) > MAX_FILAS:
            raise EjecucionRechazada("límite de filas excedido")
    return filas


def _exigir_argumentos(esquema: dict[str, Any], argumentos: dict[str, Any]) -> None:
    propiedades = esquema.get("properties") or {}
    if set(argumentos) - set(propiedades):
        raise EjecucionRechazada("argumento de más")
    for nombre in esquema.get("required") or []:
        if nombre not in argumentos:
            raise EjecucionRechazada("falta un argumento")
    for nombre, valor in argumentos.items():
        tipo = propiedades[nombre]["type"]
        if tipo == "string" and (not isinstance(valor, str) or len(valor) > 80):
            raise EjecucionRechazada("argumento inválido")
        if tipo == "integer" and (isinstance(valor, bool) or not isinstance(valor, int)):
            raise EjecucionRechazada("argumento inválido")
        if tipo == "number" and (isinstance(valor, bool) or not isinstance(valor, (int, float))):
            raise EjecucionRechazada("argumento inválido")


def _sustituir(args: dict[str, Any], argumentos: dict[str, Any]) -> dict[str, Any]:
    salida: dict[str, Any] = {}
    for clave, valor in args.items():
        if isinstance(valor, dict) and set(valor) == {"$"}:
            nombre = valor["$"]
            if nombre not in argumentos:
                raise EjecucionRechazada("falta un argumento")
            salida[clave] = argumentos[nombre]
        else:
            salida[clave] = valor
    return salida
