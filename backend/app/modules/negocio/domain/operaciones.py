from __future__ import annotations

from math import isfinite
from typing import Any

from app.modules.negocio.domain.formato import fmt, nuevo_id
from app.modules.negocio.domain.plantillas import armar_producto
from app.modules.negocio.domain.resumen_diario import conservar_movimiento
from app.shared.reloj import ahora_ms


def error_abono(fiados: dict[str, float], cliente: str, monto: float) -> str | None:
    saldo = fiados.get(cliente, 0)
    if saldo <= 0:
        return "El cliente no tiene una deuda pendiente."
    if not isfinite(monto) or monto <= 0:
        return "El abono debe ser mayor que cero."
    if monto > saldo:
        return f"El abono supera el saldo vigente de {fmt(saldo)}."
    return None


def aplicar_ops(est: dict[str, Any], ops: list[dict[str, Any]], origen: str, *, rechazadas: list[str] | None = None) -> tuple[list[str], list[str]]:
    inv, fiados = est["inventario"], est["fiados"]
    lineas: list[str] = []
    alertas: list[str] = []
    tocados: set[str] = set()
    creados: set[str] = set()

    def mov(**kw: Any) -> None:
        conservar_movimiento(est, {"id": nuevo_id(), "ts": ahora_ms(), "origen": origen, **kw})

    for op in ops:
        tipo = op.get("tipo")
        if tipo == "producto_nuevo":
            k = op["producto"]
            if k not in inv and len(inv) < 150:
                inv[k] = armar_producto(op["nombre"], op.get("unidad") or "unidad", op["precio"], op.get("costo") or 0.0, 0, 0)
                creados.add(k)
                mov(tipo="ajuste", descripcion=f"Producto nuevo: {op['nombre']} ({fmt(op['precio'])})", monto=0)
                lineas.append(f"🆕 Producto nuevo en tu catálogo: {op['nombre']} a {fmt(op['precio'])}")
            continue
        if tipo == "ingreso":
            mov(tipo="venta", descripcion=op.get("concepto") or "Venta", monto=op["monto"], margen=0)
            lineas.append(f"🛒 Venta: {op.get('concepto') or 'sin detalle'} = {fmt(op['monto'])}")
            continue
        p = inv.get(op.get("producto", ""))
        if tipo in ("venta", "fiado"):
            if not p:
                lineas.append(f"⚠️ Producto no reconocido: {op.get('producto')}")
                continue
            q = int(op["cantidad"])
            monto = round(q * p["precio"], 2)
            if q > p["stock"] and op["producto"] not in creados:
                alertas.append(f"Registraste {q} de {p['nombre']}, pero el stock era {p['stock']}. Revisa el conteo.")
            p["stock"] = max(0, p["stock"] - q)
            tocados.add(op["producto"])
            margen = round((p["precio"] - p["costo"]) * q, 2)
            if tipo == "venta":
                mov(tipo="venta", descripcion=f"{q} × {p['nombre']}", monto=monto, margen=margen,
                    producto=op["producto"], cantidad=q)
                lineas.append(f"🛒 Venta: {q} × {p['nombre']} = {fmt(monto)}")
            else:
                c = op.get("cliente") or "Cliente sin nombre"
                fiados[c] = round(fiados.get(c, 0) + monto, 2)
                mov(tipo="fiado", descripcion=f"{c}: {q} × {p['nombre']}", monto=monto, margen=margen,
                    producto=op["producto"], cantidad=q, cliente=c)
                lineas.append(f"📒 Fiado a {c}: {q} × {p['nombre']} = {fmt(monto)} (debe {fmt(fiados[c])})")
        elif tipo == "compra":
            total, det = 0.0, []
            for it in op.get("items", []):
                pi = inv.get(it.get("producto", ""))
                if not pi:
                    continue
                pi["stock"] += int(it["cantidad"])
                if it.get("costo_unit"):
                    pi["costo"] = it["costo_unit"]
                total += it["cantidad"] * (it.get("costo_unit") or pi["costo"])
                det.append(f"{it['cantidad']} {pi['nombre']}")
                tocados.add(it["producto"])
            t = round(op.get("total") or total, 2)
            prov = op.get("proveedor") or "proveedor"
            mov(tipo="compra", descripcion=f"{prov}: {', '.join(det)}", monto=t)
            lineas.append(f"🧾 Compra a {prov}: {', '.join(det)} = {fmt(t)} · stock actualizado")
        elif tipo == "gasto":
            mov(tipo="gasto", descripcion=op.get("concepto") or "Gasto", monto=op["monto"])
            lineas.append(f"💸 Gasto: {op.get('concepto') or 'sin concepto'} = {fmt(op['monto'])}")
        elif tipo == "abono":
            c = op["cliente"]
            error = error_abono(fiados, c, op["monto"])
            if error:
                if rechazadas is not None:
                    rechazadas.append(error)
                continue
            nuevo = round(fiados[c] - op["monto"], 2)
            if nuevo == 0:
                fiados.pop(c, None)
            else:
                fiados[c] = nuevo
            mov(tipo="abono", descripcion=f"{c} pagó su fiado", monto=op["monto"], cliente=c)
            lineas.append(f"💵 {c} pagó {fmt(op['monto'])} · saldo pendiente {fmt(nuevo)}")
        elif tipo == "ajuste" and p:
            antes = p["stock"]
            p["stock"] = int(op["cantidad"])
            tocados.add(op["producto"])
            mov(tipo="ajuste", descripcion=f"Conteo {p['nombre']}: {antes} → {p['stock']}", monto=0)
            lineas.append(f"📦 Conteo de estante: {p['nombre']} {antes} → {p['stock']}")

    for k in tocados - creados:
        p = inv[k]
        if p["stock"] <= p["minimo"]:
            alertas.append(f"Stock bajo: {p['nombre']} (quedan {p['stock']}, mínimo {p['minimo']}).")
    est["alertas"] = ([{"id": nuevo_id(), "ts": ahora_ms(), "texto": a} for a in alertas] + est["alertas"])[:15]
    return lineas, alertas
