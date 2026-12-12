"""Funciones custom dentro del documento de la tienda. No abre el almacén."""

from __future__ import annotations

import time
from typing import Any

MAX_FUNCIONES = 20
MAX_PROPUESTAS_DIA = 10


class TopeFunciones(Exception):
    pass


def proyeccion(est: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    inventario = [
        {"clave": clave, "nombre": p.get("nombre"), "unidad": p.get("unidad"), "precio": p.get("precio"),
         "stock": p.get("stock"), "costo": p.get("costo"), "minimo": p.get("minimo")}
        for clave, p in est.get("inventario", {}).items()
    ]
    movimientos = [
        {k: m.get(k) for k in ("tipo", "descripcion", "monto", "margen", "producto", "cantidad", "cliente", "ts")}
        for m in est.get("movimientos", [])
    ]
    fiados = [{"cliente": cliente, "monto": monto} for cliente, monto in est.get("fiados", {}).items()]
    return {"inventario": inventario, "movimientos": movimientos, "fiados": fiados}


def activas(est: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in est.get("funciones", {}).values() if f.get("estado") == "activa"]


def por_slug(est: dict[str, Any], slug: str) -> dict[str, Any] | None:
    return next((f for f in activas(est) if f.get("slug") == slug), None)


def guardar_propuesta(est: dict[str, Any], spec: dict[str, Any], slug: str, funcion_id: str) -> None:
    vigentes = [f for f in est["funciones"].values() if f.get("estado") != "archivada"]
    if len(vigentes) >= MAX_FUNCIONES or any(f.get("slug") == slug for f in vigentes):
        raise TopeFunciones("Llegaste al tope de funciones o ese nombre ya existe.")
    est["funciones"][funcion_id] = {
        "id": funcion_id, "nombre": spec["nombre"], "slug": slug, "descripcion": spec["descripcion"],
        "input_schema": spec["input_schema"], "plan": spec["plan"], "estado": "propuesta",
    }
    est["funciones_rev"] = int(est.get("funciones_rev", 0)) + 1


def cambiar_estado(est: dict[str, Any], funcion_id: str, estado: str) -> str:
    fun = est.get("funciones", {}).get(funcion_id)
    if not fun or fun.get("estado") != "propuesta" or estado not in ("activa", "archivada"):
        return "Esa función ya no está pendiente."
    fun["estado"] = estado
    est["funciones_rev"] = int(est.get("funciones_rev", 0)) + 1
    if estado == "activa":
        return f"Listo, {fun['nombre']} ya está activa."
    return f"Listo, rechacé {fun['nombre']}."


def reservar_cupo(est: dict[str, Any]) -> None:
    hoy = time.strftime("%Y-%m-%d", time.gmtime())
    uso = est.setdefault("propuestas_dia", {"dia": "", "n": 0})
    if uso.get("dia") != hoy:
        uso["dia"], uso["n"] = hoy, 0
    if int(uso.get("n", 0)) >= MAX_PROPUESTAS_DIA:
        raise TopeFunciones("Llegaste al tope de 10 propuestas hoy.")
    uso["n"] = int(uso["n"]) + 1


def devolver_cupo(est: dict[str, Any]) -> None:
    hoy = time.strftime("%Y-%m-%d", time.gmtime())
    uso = est.setdefault("propuestas_dia", {"dia": hoy, "n": 0})
    if uso.get("dia") == hoy:
        uso["n"] = max(0, int(uso.get("n", 0)) - 1)
