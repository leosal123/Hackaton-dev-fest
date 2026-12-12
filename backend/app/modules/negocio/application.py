"""
GemMype · Motor de negocio y almacén de estado (lado servidor).

Equivale a la lógica del panel (aplicarOps en el frontend) pero persistida en el servidor
para que el webhook de WhatsApp tenga memoria entre mensajes.
En producción este módulo escribiría en Firestore; aquí usa un JSON con escritura atómica.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import Any, TypedDict

from app import config
from app.modules.negocio.domain.comandos import (
    CLAVES_IDEMPOTENCIA_MAX,
    ClaveReutilizada,
    ComandoDuplicado,
    ComandoSinEfecto,
    RecursoInexistente,
    huella_operacion,
)
from app.modules.negocio.domain.estado import aplicar_rubro, estado_inicial, log_chat, log_traza, normalizar, reiniciar
from app.modules.negocio.domain.formato import fmt
from app.modules.negocio.domain.operaciones import aplicar_ops
from app.modules.negocio.domain.plantillas import NOMBRE_RUBRO, PLANTILLAS, RUBROS
from app.modules.negocio.domain.repositorio import Repositorio
from app.modules.negocio.domain.resumen_diario import resumen_diario
from app.modules.negocio.infrastructure.repo_firestore import RepoFirestore
from app.modules.negocio.infrastructure.repo_json import RepoJson

__all__ = [
    "NOMBRE_RUBRO", "PLANTILLAS", "RUBROS", "ClaveReutilizada", "ComandoDuplicado", "ComandoSinEfecto", "RecursoInexistente",
    "aplicar_ops", "aplicar_rubro", "contar", "contexto_para_ia", "ejecutar_comando", "eliminar", "enmascarar", "estado_inicial",
    "ficha", "fmt", "huella_operacion", "kpis_hoy", "leer", "listar", "log_chat", "log_traza", "normalizar", "reiniciar",
    "resumen", "snapshot", "transaccion", "usar_cuota",
]

USAR_FIRESTORE = config.ajustes().gemmype_store.lower() == "firestore"
_json = RepoJson()
_firestore = RepoFirestore()
_cache_conteo: dict[str, float] = {"ts": 0.0, "n": 0}


def _repo() -> Repositorio:
    return _firestore if USAR_FIRESTORE else _json


def leer(numero: str) -> dict[str, Any] | None:
    """Lectura SIN escritura (la usa el panel en vivo, que consulta cada pocos segundos)."""
    return _repo().leer(numero)


def contar() -> int:
    """Cantidad de tiendas registradas (con caché de 60 s: se usa para el tope del registro abierto)."""
    if time.monotonic() - _cache_conteo["ts"] < 60 and _cache_conteo["ts"]:
        return int(_cache_conteo["n"])
    n = _repo().contar()
    _cache_conteo.update(ts=time.monotonic(), n=n)
    return n


def listar(limite: int = 200) -> list[tuple[str, dict[str, Any]]]:
    """Todas las tiendas (id = teléfono). Para la vista de administración; en producción serían agregados."""
    return _repo().listar(limite)


def transaccion(numero: str, fn: Callable[[dict[str, Any]], Any]) -> Any:
    """Lee el estado del negocio, ejecuta fn(estado) y guarda. Serializa accesos concurrentes."""
    res, nueva = _repo().transaccion(numero, fn)
    if nueva:
        _cache_conteo["ts"] = 0.0  # tienda nueva: el tope MAX_TIENDAS no debe esperar 60 s para verla
    return res


def eliminar(numero: str) -> None:
    _repo().eliminar(numero)


def snapshot(numero: str) -> dict[str, Any]:
    return transaccion(numero, lambda e: json.loads(json.dumps(e)))


def usar_cuota(est: dict[str, Any], limite: int) -> bool:
    """Tope diario de mensajes por tienda: protege la cuota de Gemini cuando hay muchas tiendas."""
    hoy = time.strftime("%Y-%m-%d", time.gmtime())
    u = est["uso"]
    if u.get("dia") != hoy:
        u["dia"], u["n"] = hoy, 0
    if u["n"] >= limite:
        return False
    u["n"] += 1
    return True


def enmascarar(numero: str) -> str:
    """+51 9•• ••• 622: el panel nunca muestra el teléfono completo."""
    if numero.isdigit() and len(numero) > 6:
        return f"+{numero[:2]} {numero[2]}•• ••• {numero[-3:]}"
    return ""


class KpisHoy(TypedDict):
    ventas: float
    credito: float
    gastos: float
    margen: float
    por_cobrar: float
    movimientos: int
    parcial: bool


def kpis_hoy(est: dict[str, Any], ahora: int | None = None) -> KpisHoy:
    hoy = resumen_diario(est, ahora)
    return {"ventas": (hoy["contado"] + hoy["credito"]) / 100, "credito": hoy["credito"] / 100,
            "gastos": hoy["gastos"] / 100, "margen": hoy["margen"] / 100,
            "por_cobrar": round(sum(est["fiados"].values()), 2),
            "movimientos": hoy["movimientos"], "parcial": hoy["parcial"]}


def ficha(numero: str, est: dict[str, Any], id_publico: str, ahora: int | None = None) -> dict[str, Any]:
    """Resumen de una tienda para la vista de todas las tiendas (sin chat ni datos de clientes)."""
    perfil = est["perfil"]
    ultima = max([m["ts"] for m in est["movimientos"][:1]] + [c["ts"] for c in est["chat"][:1]] + [0])
    return {"id": id_publico, "nombre": perfil.get("nombre") or "Tienda sin nombre",
            "rubro": perfil.get("rubro"), "rubro_nombre": NOMBRE_RUBRO.get(perfil.get("rubro") or ""),
            "etapa": perfil.get("etapa"), "telefono": enmascarar(numero), "simulada": bool(est.get("demo")),
            "kpis": kpis_hoy(est, ahora), "movimientos": len(est["movimientos"]), "productos": len(est["inventario"]),
            "stock_bajo": sum(1 for p in est["inventario"].values() if p["minimo"] > 0 and p["stock"] <= p["minimo"]),
            "ultima": ultima, "creado": est.get("creado", 0)}


def contexto_para_ia(est: dict[str, Any]) -> tuple[dict[str, Any], dict[str, float]]:
    cat = {k: {"nombre": p["nombre"], "unidad": p["unidad"], "precio": p["precio"], "stock": p["stock"]}
           for k, p in est["inventario"].items()}
    return cat, est["fiados"]


def ejecutar_comando(est: dict[str, Any], clave: str, op: dict[str, Any], origen: str = "panel") -> None:
    claves = est["claves_idempotencia"]
    huella = huella_operacion(op)
    previa = next((c for c in claves if c["clave"] == clave), None)
    if previa:
        raise ComandoDuplicado(clave) if previa["huella"] == huella else ClaveReutilizada(clave)
    if op["tipo"] == "ajuste" and op["producto"] not in est["inventario"]:
        raise RecursoInexistente("Producto no encontrado")
    if op["tipo"] == "abono" and op["cliente"] not in est["fiados"]:
        raise RecursoInexistente("Cliente no encontrado")
    rechazadas: list[str] = []
    lineas, _ = aplicar_ops(est, [op], origen, rechazadas=rechazadas)
    if not lineas:
        raise ComandoSinEfecto(rechazadas[0] if rechazadas else "El comando no tuvo efecto")
    claves.append({"clave": clave, "huella": huella})
    del claves[:-CLAVES_IDEMPOTENCIA_MAX]


def resumen(est: dict[str, Any]) -> str:
    hoy = resumen_diario(est)
    contado, credito = hoy["contado"], hoy["credito"]
    titulo = "Resumen parcial de hoy" if hoy["parcial"] else "Resumen de hoy"
    t = (f"📊 {titulo}:\n• Vendiste {fmt((contado + credito) / 100)} ({fmt(contado / 100)} al contado y {fmt(credito / 100)} fiado)\n"
         f"• Gastaste {fmt(hoy['gastos'] / 100)} · ganancia estimada {fmt(hoy['margen'] / 100)}")
    if hoy["parcial"]:
        t += "\n• Puede haber movimientos de hoy que el sistema anterior ya no conserva."
    por_prod = {k: cantidad for k, cantidad in hoy["unidades"].items() if k in est["inventario"]}
    if por_prod:
        k = max(por_prod, key=por_prod.get)  # type: ignore[arg-type]
        etiqueta = "Lo más vendido según el registro disponible" if hoy["parcial"] else "Lo más vendido"
        t += f"\n• {etiqueta}: {est['inventario'][k]['nombre']} ({por_prod[k]})"
    deudores = sorted(est["fiados"].items(), key=lambda x: -x[1])
    if deudores:
        t += f"\n\n🧾 Te deben {fmt(sum(v for _, v in deudores))}:\n" + "\n".join(f"• {c}: {fmt(v)}" for c, v in deudores)
    else:
        t += "\n\n🧾 Nadie te debe. ¡Bien!"
    bajos = [f"{p['nombre']} ({p['stock']})" for p in est["inventario"].values() if p["stock"] <= p["minimo"]]
    if bajos:
        t += f"\n\n⚠️ Por reponer: {', '.join(bajos)}"
    return t
