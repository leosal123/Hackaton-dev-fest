from __future__ import annotations

import re
from typing import Any

NOMBRES = frozenset({"registrar_venta", "registrar_fiado", "registrar_abono", "registrar_compra", "registrar_gasto", "ajustar_stock",
                     "crear_producto", "consultar_tipo_boleta", "pedir_confirmacion", "responder"})

def _entero(v: Any, minimo: int = 0, maximo: int = 10_000) -> int | None:
    try:
        n = int(round(float(v)))
    except (TypeError, ValueError, OverflowError):
        return None
    return n if minimo <= n <= maximo else None


def _monto(v: Any) -> float | None:
    try:
        n = round(float(v), 2)
    except (TypeError, ValueError):
        return None
    return n if 0 < n <= 1_000_000 else None


def _txt(v: Any, largo: int = 80) -> str:
    return str(v or "").strip()[:largo]


def validar(llamadas: list[Any], catalogo: dict[str, Any], *, veredictos: list[dict[str, Any]] | None = None, es_foto: bool = False) -> dict[str, Any]:
    marcas: dict[int, str | None] = {}
    ops: list[dict[str, Any]] = []
    descartadas: list[str] = []
    salida: dict[str, Any] = {"respuesta": "", "intencion": "otro", "transcripcion": "", "confirmacion": None,
                              "boleta": None}
    vistas: list[dict[str, Any]] = []

    catalogo = dict(catalogo)  # copia: aquí se añaden los productos que cree el modelo en este mismo mensaje

    def prod(p: Any) -> str | None:
        k = _txt(p, 40).lower()
        return k if k in catalogo else None

    # Una foto de compra también debe pasar por la conciliación si el modelo propone una escritura directa.
    con_boleta = any(c.name == "consultar_tipo_boleta" for c in llamadas)
    compra_fotografiada = es_foto and not con_boleta and any(c.name == "registrar_compra" for c in llamadas)
    requiere_confirmacion = con_boleta or compra_fotografiada

    # Pasada 1: productos nuevos (el modelo puede llamarlos después de la venta que los usa)
    for indice, c in enumerate(llamadas):
        if c.name != "crear_producto" or requiere_confirmacion:
            continue
        a = dict(c.args or {})
        nombre, precio = _txt(a.get("nombre"), 40), _monto(a.get("precio_venta"))
        clave = re.sub(r"[^a-z0-9]+", "_", nombre.lower().translate(str.maketrans("áéíóúñü", "aeiounu"))).strip("_")[:30]
        if not nombre or not precio or not clave:
            descartadas.append("crear_producto: nombre/precio inválidos")
            marcas[indice] = "datos_incompletos"
            continue
        if clave in catalogo or sum(o["tipo"] == "producto_nuevo" for o in ops) >= 10:
            marcas[indice] = "datos_incompletos" if clave in catalogo else "limite_excedido"
            continue
        marcas[indice] = None
        ops.append({"tipo": "producto_nuevo", "producto": clave, "nombre": nombre,
                    "unidad": _txt(a.get("unidad"), 20) or "unidad", "precio": precio,
                    "costo": _monto(a.get("costo")) or 0.0})
        catalogo[clave] = {"nombre": nombre, "unidad": _txt(a.get("unidad"), 20) or "unidad", "precio": precio, "stock": 0}

    for indice, c in enumerate(llamadas):
        nombre, a = c.name, dict(c.args or {})
        vistas.append({"nombre": nombre, "args": a})
        if compra_fotografiada and nombre == "registrar_compra":
            nombre = "consultar_tipo_boleta"
            a = {**a, "comercio": a.get("proveedor"), "sugerencia": "compra"}
        if requiere_confirmacion and nombre not in ("consultar_tipo_boleta", "responder"):
            marcas[indice] = "datos_incompletos"
            descartadas.append(f"{nombre}: boleta pendiente de confirmación")
            continue
        cantidad_ops = len(ops)
        confirmacion_anterior = salida["confirmacion"]
        boleta_anterior = salida["boleta"]
        try:
            if nombre in ("registrar_venta", "registrar_fiado"):
                p, q = prod(a.get("producto")), _entero(a.get("cantidad"), 1)
                if not p or not q:
                    descartadas.append(f"{nombre}: producto/cantidad inválidos")
                    continue
                op = {"tipo": "venta" if nombre == "registrar_venta" else "fiado", "producto": p, "cantidad": q}
                if nombre == "registrar_fiado":
                    op["cliente"] = _txt(a.get("cliente"), 40) or "Cliente sin nombre"
                ops.append(op)
            elif nombre == "registrar_abono":
                m, cl = _monto(a.get("monto")), _txt(a.get("cliente"), 40)
                if m and cl:
                    ops.append({"tipo": "abono", "cliente": cl, "monto": m})
                else:
                    descartadas.append("registrar_abono: datos incompletos")
            elif nombre == "registrar_compra":
                items = []
                for it in (a.get("items") or [])[:30]:
                    p, q = prod(it.get("producto")), _entero(it.get("cantidad"), 1)
                    if p and q:
                        item = {"producto": p, "cantidad": q}
                        cu = _monto(it.get("costo_unitario"))
                        if cu:
                            item["costo_unit"] = cu
                        items.append(item)
                if items:
                    op = {"tipo": "compra", "proveedor": _txt(a.get("proveedor"), 60) or "Proveedor", "items": items}
                    if (t := _monto(a.get("total"))):
                        op["total"] = t
                    ops.append(op)
                else:
                    descartadas.append("registrar_compra: sin ítems del catálogo")
            elif nombre == "registrar_gasto":
                m = _monto(a.get("monto"))
                if m:
                    ops.append({"tipo": "gasto", "concepto": _txt(a.get("concepto"), 60) or "Gasto", "monto": m})
            elif nombre == "ajustar_stock":
                p, q = prod(a.get("producto")), _entero(a.get("cantidad_contada"), 0)
                if p and q is not None:
                    ops.append({"tipo": "ajuste", "producto": p, "cantidad": q})
                else:
                    descartadas.append("ajustar_stock: producto/cantidad inválidos")
            elif nombre == "pedir_confirmacion":
                opciones = [{"etiqueta": _txt(o.get("etiqueta"), 60), "producto": prod(o.get("producto"))}
                            for o in (a.get("opciones") or [])[:4]]
                opciones = [o for o in opciones if o["producto"]]
                tipo = a.get("tipo_operacion") if a.get("tipo_operacion") in ("venta", "fiado") else "venta"
                if opciones:
                    salida["confirmacion"] = {
                        "pregunta": _txt(a.get("pregunta"), 300),
                        "accion": {"tipo": tipo, "cantidad": _entero(a.get("cantidad"), 1) or 1,
                                   "cliente": _txt(a.get("cliente"), 40) or None},
                        "opciones": opciones,
                    }
            elif nombre == "crear_producto":
                pass  # ya procesada en la pasada 1
            elif nombre == "consultar_tipo_boleta":
                total = None if isinstance(a.get("total"), bool) else _monto(a.get("total"))
                originales = a.get("items")
                items = []
                if isinstance(originales, list):
                    for it in originales[:30]:
                        if not isinstance(it, dict):
                            continue
                        cantidad = it.get("cantidad")
                        p, q = prod(it.get("producto")), _entero(cantidad, 1)
                        if p and q is not None and not isinstance(cantidad, bool) and float(cantidad) == q:
                            item = {"producto": p, "cantidad": q}
                            if it.get("costo_unitario") is not None:
                                cu = _monto(it["costo_unitario"])
                                if not cu or isinstance(it["costo_unitario"], bool):
                                    continue
                                item["costo_unit"] = cu
                            items.append(item)
                if total:
                    sug = a.get("sugerencia") if a.get("sugerencia") in ("compra", "gasto", "venta") else "gasto"
                    boleta = {"comercio": _txt(a.get("comercio"), 60) or "Comercio", "total": total,
                              "resumen": _txt(a.get("resumen"), 160), "sugerencia": sug, "items": items}
                    if originales is not None and (not isinstance(originales, list) or len(items) != len(originales)):
                        boleta["detalle_incompleto"] = True
                    salida["boleta"] = boleta
                else:
                    descartadas.append("consultar_tipo_boleta: sin total legible")
            elif nombre == "responder":
                salida["respuesta"] = _txt(a.get("mensaje"), 500)
                salida["intencion"] = _txt(a.get("intencion"), 20) or "otro"
                salida["transcripcion"] = _txt(a.get("transcripcion"), 1000)
            else:
                descartadas.append(f"herramienta desconocida: {nombre}")
        finally:
            if nombre != "crear_producto":
                aceptada = (len(ops) > cantidad_ops or nombre == "responder"
                            or salida["confirmacion"] is not confirmacion_anterior or salida["boleta"] is not boleta_anterior)
                marcas[indice] = None if aceptada else (
                    "herramienta_desconocida" if nombre not in NOMBRES else "datos_incompletos"
                )

    if requiere_confirmacion and not salida["boleta"]:
        salida["respuesta"] = "No registré la boleta. Reenvía una foto donde se vea el total y el detalle."
        salida["intencion"] = "otro"
    salida.update({"operaciones": ops, "descartadas": descartadas, "llamadas": vistas})
    if veredictos is not None:
        for indice, llamada in enumerate(llamadas):
            motivo = marcas.get(indice, "datos_incompletos")
            veredictos.append({"nombre": llamada.name if llamada.name in NOMBRES else "desconocida",
                               "estado": "aceptada" if motivo is None else "descartada", "motivo": motivo})
    return salida
