from __future__ import annotations

from decimal import Decimal

REENVIO = (
    "Reenvía una foto clara de la boleta y escribe los nombres tal como figuran en tu catálogo, "
    "las cantidades, los importes unitarios y el total."
)
DETALLE_INCOMPLETO = "Faltan productos del catálogo o cantidades completas en el detalle de la boleta."


def _centimos(valor: object) -> int | None:
    if type(valor) not in (int, float):
        return None
    monto = Decimal(str(valor))
    if not monto.is_finite() or not 0 < monto <= 1_000_000:
        return None
    centimos = monto * 100
    return int(centimos) if centimos == centimos.to_integral_value() else None


def _pedir_correccion(motivo: str) -> str:
    return f"⚠️ No registré la boleta. {motivo} {REENVIO}"


def discrepancia_boleta(p: dict, eleccion: str, inventario: dict) -> str | None:
    if eleccion not in ("compra", "venta"):
        return None

    total = _centimos(p.get("total"))
    if total is None:
        return _pedir_correccion("El total de la boleta no es válido.")
    items = p.get("items")
    if p.get("detalle_incompleto") or (items is not None and not isinstance(items, list)):
        return _pedir_correccion(DETALLE_INCOMPLETO)
    if not items:
        return None

    detalle = 0
    costos_actualizados: dict[str, int] = {}
    for item in items:
        if not isinstance(item, dict):
            return _pedir_correccion(DETALLE_INCOMPLETO)
        clave, cantidad = item.get("producto"), item.get("cantidad")
        producto = inventario.get(clave) if isinstance(clave, str) else None
        if not producto or type(cantidad) is not int or not 1 <= cantidad <= 10_000:
            return _pedir_correccion(DETALLE_INCOMPLETO)

        if eleccion == "compra":
            if item.get("costo_unit") is not None:
                unitario = _centimos(item["costo_unit"])
                if unitario is not None:
                    costos_actualizados[clave] = unitario
            else:
                unitario = costos_actualizados.get(clave, _centimos(producto.get("costo")))
            if unitario is None:
                return _pedir_correccion("Falta un costo unitario válido en la boleta o en el catálogo.")
        else:
            unitario = _centimos(producto.get("precio"))
            if unitario is None:
                return _pedir_correccion("Falta un precio de venta válido en el catálogo.")
        detalle += cantidad * unitario

    if detalle != total:
        return _pedir_correccion(f"El detalle suma S/ {detalle / 100:.2f} y el total de la boleta es S/ {total / 100:.2f}.")
    return None
