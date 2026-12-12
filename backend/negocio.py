"""
GemMype · Motor de negocio y almacén de estado (lado servidor).

Equivale a la lógica del panel (aplicarOps en el frontend) pero persistida en el servidor
para que el webhook de WhatsApp tenga memoria entre mensajes.
En producción este módulo escribiría en Firestore; aquí usa un JSON con escritura atómica.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

RUTA = Path(os.getenv("GEMMYPE_DATA", Path(__file__).resolve().parent / "data" / "estado.json"))
_lock = threading.Lock()


def _uid() -> str:
    return uuid.uuid4().hex[:8]


def _ahora_ms() -> int:
    return int(time.time() * 1000)


def fmt(n: float) -> str:
    return f"S/ {float(n or 0):.2f}"


# Cloud Run corre en UTC: sin esto «hoy» se reiniciaría a las 7 p. m. en Perú. Perú no tiene horario de verano.
ZONA = timezone(timedelta(hours=float(os.getenv("TZ_OFFSET_HORAS", "-5") or -5)))


def es_hoy(ts_ms: int) -> bool:
    return datetime.fromtimestamp(ts_ms / 1000, ZONA).date() == datetime.now(ZONA).date()


def _prod(nombre: str, unidad: str, precio: float, costo: float, stock: int, minimo: int) -> dict[str, Any]:
    return {"nombre": nombre, "unidad": unidad, "precio": precio, "costo": costo, "stock": stock, "minimo": minimo}


# Catálogos iniciales por rubro. El dueño elige uno al empezar; luego se ajusta con sus mensajes.
PLANTILLAS: dict[str, dict[str, dict[str, Any]]] = {
    "bodega": {
        "arroz": _prod("Arroz", "saco 5 kg", 22.0, 18.5, 14, 5),
        "leche": _prod("Leche evaporada", "caja", 4.8, 3.9, 30, 10),
        "aceite": _prod("Aceite vegetal", "botella 1 L", 9.5, 8.2, 8, 6),
        "azucar": _prod("Azúcar rubia", "bolsa 1 kg", 4.2, 3.5, 12, 8),
        "huevos": _prod("Huevos", "jaba x30", 15.0, 12.5, 5, 3),
        "fideos": _prod("Fideos", "paquete 500 g", 3.2, 2.4, 25, 10),
        "gaseosa": _prod("Gaseosa", "botella 3 L", 10.5, 8.6, 9, 6),
    },
    "cafeteria": {
        "cafe": _prod("Café americano", "taza", 6.0, 1.8, 60, 15),
        "capuchino": _prod("Capuchino", "taza", 9.0, 2.6, 50, 15),
        "latte": _prod("Latte", "taza", 10.0, 3.0, 40, 12),
        "tostada_salmon": _prod("Tostada de salmón", "porción", 18.0, 8.5, 12, 4),
        "sandwich": _prod("Sándwich de pollo", "unidad", 12.0, 5.5, 20, 6),
        "torta": _prod("Porción de torta", "porción", 10.0, 4.0, 14, 4),
        "jugo": _prod("Jugo natural", "vaso", 8.0, 2.5, 30, 10),
        "agua": _prod("Agua mineral", "botella", 4.0, 1.5, 40, 12),
    },
    "ferreteria": {
        "cemento": _prod("Cemento", "bolsa 42.5 kg", 32.0, 27.0, 40, 10),
        "clavos": _prod("Clavos 3\"", "kg", 7.5, 5.5, 25, 8),
        "pintura": _prod("Pintura látex", "galón", 48.0, 36.0, 10, 4),
        "tubo_pvc": _prod("Tubo PVC 1/2\"", "unidad", 9.0, 6.5, 30, 10),
        "cable": _prod("Cable eléctrico 2.5 mm", "metro", 2.8, 1.9, 150, 40),
        "foco_led": _prod("Foco LED 9 W", "unidad", 6.0, 3.8, 35, 10),
        "brocha": _prod("Brocha 3\"", "unidad", 8.0, 5.0, 12, 4),
    },
    "botica": {
        "paracetamol": _prod("Paracetamol 500 mg", "blíster x10", 2.5, 1.4, 80, 20),
        "ibuprofeno": _prod("Ibuprofeno 400 mg", "blíster x10", 4.0, 2.4, 60, 15),
        "alcohol": _prod("Alcohol 70°", "frasco 250 ml", 5.0, 3.2, 30, 8),
        "vitamina_c": _prod("Vitamina C", "tubo x10", 9.0, 6.0, 25, 8),
        "suero_oral": _prod("Suero oral", "sobre", 3.0, 1.8, 40, 12),
        "curitas": _prod("Curitas", "caja x20", 5.5, 3.5, 20, 6),
        "mascarilla": _prod("Mascarilla", "caja x50", 18.0, 12.0, 10, 3),
    },
    "ropa": {
        "polo": _prod("Polo de algodón", "unidad", 35.0, 18.0, 40, 10),
        "jean": _prod("Jean", "unidad", 89.0, 52.0, 20, 6),
        "casaca": _prod("Casaca", "unidad", 129.0, 78.0, 10, 3),
        "vestido": _prod("Vestido", "unidad", 99.0, 55.0, 12, 4),
        "medias": _prod("Medias", "par", 8.0, 3.5, 60, 15),
        "zapatillas": _prod("Zapatillas", "par", 149.0, 95.0, 8, 3),
        "gorra": _prod("Gorra", "unidad", 25.0, 11.0, 15, 5),
    },
    "otro": {},
}
RUBROS: list[tuple[str, str]] = [
    ("bodega", "Bodega / minimarket"), ("cafeteria", "Cafetería / restaurante"), ("ferreteria", "Ferretería"),
    ("botica", "Botica / farmacia"), ("ropa", "Ropa / boutique"), ("otro", "Otro rubro"),
]
NOMBRE_RUBRO = dict(RUBROS)


def _perfil_vacio() -> dict[str, Any]:
    return {"etapa": None, "rubro": None, "nombre": None}


def estado_inicial(rubro: str | None = None) -> dict[str, Any]:
    inv = json.loads(json.dumps(PLANTILLAS.get(rubro or "", {})))
    return {"inventario": inv, "fiados": {}, "movimientos": [], "alertas": [], "vistos": [], "pendiente": None,
            "perfil": _perfil_vacio(), "chat": [], "traza": [], "panel_gen": 0, "uso": {"dia": "", "n": 0},
            "pendiente_reinicio": None, "claves_idempotencia": [], "creado": _ahora_ms()}


def normalizar(est: dict[str, Any]) -> dict[str, Any]:
    """Rellena campos que no existían en documentos guardados con versiones anteriores."""
    est.setdefault("perfil", _perfil_vacio())
    est.setdefault("chat", [])
    est.setdefault("traza", [])
    est.setdefault("panel_gen", 0)
    est.setdefault("uso", {"dia": "", "n": 0})
    est.setdefault("creado", _ahora_ms())
    for k in ("inventario", "fiados"):
        est.setdefault(k, {})
    for k in ("movimientos", "alertas", "vistos"):
        est.setdefault(k, [])
    est.setdefault("pendiente", None)
    est.setdefault("pendiente_reinicio", None)  # ms del último /reiniciar a la espera de confirmación
    est.setdefault("claves_idempotencia", [])
    return est


def aplicar_rubro(est: dict[str, Any], rubro: str) -> None:
    """Empieza de cero con el catálogo del rubro elegido (conserva el historial de chat)."""
    nuevo = estado_inicial(rubro)
    for k in ("inventario", "fiados", "movimientos", "alertas", "pendiente"):
        est[k] = nuevo[k]
    est["perfil"] = {"etapa": "nombre", "rubro": rubro, "nombre": None}


def reiniciar(est: dict[str, Any]) -> None:
    nuevo = estado_inicial()
    for k in ("inventario", "fiados", "movimientos", "alertas", "pendiente", "pendiente_reinicio", "perfil", "traza"):
        est[k] = nuevo[k]


def log_chat(est: dict[str, Any], rol: str, texto: str, tipo: str = "texto") -> None:
    """Espejo de la conversación para el panel en vivo (lo más nuevo primero, máx. 40)."""
    est["chat"].insert(0, {"id": _uid(), "ts": _ahora_ms(), "rol": rol, "tipo": tipo, "texto": str(texto)[:900]})
    del est["chat"][40:]


def log_traza(est: dict[str, Any], r: dict[str, Any], origen: str) -> None:
    """Qué hicieron los agentes con el último mensaje (para mostrarlo en el panel en vivo)."""
    llamadas = [{"nombre": c["nombre"], "args": json.dumps(c["args"], ensure_ascii=False, default=str)[:240]}
                for c in r.get("llamadas", [])[:10]]
    est["traza"].insert(0, {"id": _uid(), "ts": _ahora_ms(), "origen": origen, "modelo": r.get("modelo", ""),
                            "ms": r.get("ms", 0), "intencion": r.get("intencion", ""),
                            "transcripcion": str(r.get("transcripcion", ""))[:400], "llamadas": llamadas,
                            "descartadas": [str(d)[:100] for d in r.get("descartadas", [])[:5]]})
    del est["traza"][8:]


# ---------------------------------------------------------------------------
# Almacén: un estado por número de dueño, con bloqueo y escritura atómica
# ---------------------------------------------------------------------------
def _leer() -> dict[str, Any]:
    try:
        return json.loads(RUTA.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def _escribir(todo: dict[str, Any]) -> None:
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    tmp = RUTA.with_suffix(".tmp")
    tmp.write_text(json.dumps(todo, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, RUTA)


USAR_FIRESTORE = os.getenv("GEMMYPE_STORE", "archivo").lower() == "firestore"
_db: Any = None


def _ref_firestore(numero: str) -> Any:
    global _db
    from google.cloud import firestore  # import diferido: solo se necesita en producción

    if _db is None:
        _db = firestore.Client()  # en Cloud Run usa la cuenta de servicio, sin claves en el código
    return _db.collection("negocios").document(numero)


def leer(numero: str) -> dict[str, Any] | None:
    """Lectura SIN escritura (la usa el panel en vivo, que consulta cada pocos segundos)."""
    if USAR_FIRESTORE:
        snap = _ref_firestore(numero).get()
        return normalizar(snap.to_dict()) if snap.exists else None
    est = _leer().get(numero)
    return normalizar(est) if est else None


_cache_conteo: dict[str, float] = {"ts": 0.0, "n": 0}


def contar() -> int:
    """Cantidad de tiendas registradas (con caché de 60 s: se usa para el tope del registro abierto)."""
    if time.monotonic() - _cache_conteo["ts"] < 60 and _cache_conteo["ts"]:
        return int(_cache_conteo["n"])
    if USAR_FIRESTORE:
        _ref_firestore("x")  # asegura el cliente
        n = int(_db.collection("negocios").count().get()[0][0].value)
    else:
        n = len(_leer())
    _cache_conteo.update(ts=time.monotonic(), n=n)
    return n


def listar(limite: int = 200) -> list[tuple[str, dict[str, Any]]]:
    """Todas las tiendas (id = teléfono). Para la vista de administración; en producción serían agregados."""
    if USAR_FIRESTORE:
        _ref_firestore("x")
        return [(d.id, normalizar(d.to_dict())) for d in _db.collection("negocios").limit(limite).stream()]
    return [(k, normalizar(v)) for k, v in list(_leer().items())[:limite]]


def _transaccion_firestore(numero: str, fn: Callable[[dict[str, Any]], Any]) -> Any:
    """Un documento por dueño en negocios/{numero}; lectura-modificación-escritura transaccional."""
    from google.cloud import firestore

    ref = _ref_firestore(numero)
    db = ref._client  # noqa: SLF001

    @firestore.transactional
    def ejecutar(tx: Any) -> Any:
        snap = ref.get(transaction=tx)
        creada[:] = [not snap.exists]
        est = normalizar(snap.to_dict()) if snap.exists else estado_inicial()
        res = fn(est)  # fn solo toca `est`, así que puede reintentarse sin efectos secundarios
        tx.set(ref, est)
        return res

    creada: list[bool] = []
    res = ejecutar(db.transaction())
    if creada and creada[0]:
        _cache_conteo["ts"] = 0.0  # tienda nueva: el tope MAX_TIENDAS no debe esperar 60 s para verla
    return res


def transaccion(numero: str, fn: Callable[[dict[str, Any]], Any]) -> Any:
    """Lee el estado del negocio, ejecuta fn(estado) y guarda. Serializa accesos concurrentes."""
    if USAR_FIRESTORE:
        return _transaccion_firestore(numero, fn)
    with _lock:
        todo = _leer()
        nueva = numero not in todo
        est = normalizar(todo.get(numero) or estado_inicial())
        res = fn(est)
        todo[numero] = est
        _escribir(todo)
        if nueva:
            _cache_conteo["ts"] = 0.0  # tienda nueva: invalida la caché de contar() para que el tope sea preciso
        return res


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


def kpis_hoy(est: dict[str, Any]) -> dict[str, float]:
    hoy = [m for m in est["movimientos"] if es_hoy(m["ts"])]
    suma = lambda tipos: round(sum(m.get("monto") or 0 for m in hoy if m["tipo"] in tipos), 2)  # noqa: E731
    return {"ventas": suma(("venta", "fiado")), "gastos": suma(("gasto", "compra")),
            "margen": round(sum(m.get("margen") or 0 for m in hoy if m["tipo"] in ("venta", "fiado")), 2),
            "por_cobrar": round(sum(est["fiados"].values()), 2)}


def ficha(numero: str, est: dict[str, Any], id_publico: str) -> dict[str, Any]:
    """Resumen de una tienda para la vista de todas las tiendas (sin chat ni datos de clientes)."""
    perfil = est["perfil"]
    ultima = max([m["ts"] for m in est["movimientos"][:1]] + [c["ts"] for c in est["chat"][:1]] + [0])
    return {"id": id_publico, "nombre": perfil.get("nombre") or "Tienda sin nombre",
            "rubro": perfil.get("rubro"), "rubro_nombre": NOMBRE_RUBRO.get(perfil.get("rubro") or ""),
            "etapa": perfil.get("etapa"), "telefono": enmascarar(numero), "simulada": bool(est.get("demo")),
            "kpis": kpis_hoy(est), "movimientos": len(est["movimientos"]), "productos": len(est["inventario"]),
            "stock_bajo": sum(1 for p in est["inventario"].values() if p["minimo"] > 0 and p["stock"] <= p["minimo"]),
            "ultima": ultima, "creado": est.get("creado", 0)}


def contexto_para_ia(est: dict[str, Any]) -> tuple[dict[str, Any], dict[str, float]]:
    cat = {k: {"nombre": p["nombre"], "unidad": p["unidad"], "precio": p["precio"], "stock": p["stock"]}
           for k, p in est["inventario"].items()}
    return cat, est["fiados"]


# ---------------------------------------------------------------------------
# Aplicar operaciones validadas
# ---------------------------------------------------------------------------
def aplicar_ops(est: dict[str, Any], ops: list[dict[str, Any]], origen: str) -> tuple[list[str], list[str]]:
    inv, fiados = est["inventario"], est["fiados"]
    lineas: list[str] = []
    alertas: list[str] = []
    tocados: set[str] = set()
    creados: set[str] = set()

    def mov(**kw: Any) -> None:
        est["movimientos"].insert(0, {"id": _uid(), "ts": _ahora_ms(), "origen": origen, **kw})
        del est["movimientos"][200:]  # un documento de Firestore admite hasta 1 MiB

    for op in ops:
        tipo = op.get("tipo")
        if tipo == "producto_nuevo":
            k = op["producto"]
            if k not in inv and len(inv) < 150:
                inv[k] = _prod(op["nombre"], op.get("unidad") or "unidad", op["precio"], op.get("costo") or 0.0, 0, 0)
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
            nuevo = max(0.0, round(fiados.get(c, 0) - op["monto"], 2))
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
    est["alertas"] = ([{"id": _uid(), "ts": _ahora_ms(), "texto": a} for a in alertas] + est["alertas"])[:15]
    return lineas, alertas


CLAVES_IDEMPOTENCIA_MAX = 100


class ComandoDuplicado(Exception):
    pass


class ClaveReutilizada(Exception):
    pass


class RecursoInexistente(Exception):
    pass


class ComandoSinEfecto(Exception):
    pass


def huella_operacion(op: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(op, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def ejecutar_comando(est: dict[str, Any], clave: str, op: dict[str, Any]) -> None:
    claves = est["claves_idempotencia"]
    huella = huella_operacion(op)
    previa = next((c for c in claves if c["clave"] == clave), None)
    if previa:
        raise ComandoDuplicado(clave) if previa["huella"] == huella else ClaveReutilizada(clave)
    if op["tipo"] == "ajuste" and op["producto"] not in est["inventario"]:
        raise RecursoInexistente("Producto no encontrado")
    if op["tipo"] == "abono" and op["cliente"] not in est["fiados"]:
        raise RecursoInexistente("Cliente no encontrado")
    lineas, _ = aplicar_ops(est, [op], "panel")
    if not lineas:
        raise ComandoSinEfecto(clave)
    claves.append({"clave": clave, "huella": huella})
    del claves[:-CLAVES_IDEMPOTENCIA_MAX]


def resumen(est: dict[str, Any]) -> str:
    hoy = [m for m in est["movimientos"] if es_hoy(m["ts"])]
    suma = lambda tipos: sum(m.get("monto", 0) for m in hoy if m["tipo"] in tipos)  # noqa: E731
    contado, credito, gastos = suma(["venta"]), suma(["fiado"]), suma(["gasto", "compra"])
    margen = sum(m.get("margen", 0) for m in hoy if m["tipo"] in ("venta", "fiado"))
    por_prod: dict[str, int] = {}
    for m in hoy:
        if m.get("producto") and m["tipo"] in ("venta", "fiado"):
            por_prod[m["producto"]] = por_prod.get(m["producto"], 0) + m["cantidad"]
    t = (f"📊 Resumen de hoy:\n• Vendiste {fmt(contado + credito)} ({fmt(contado)} al contado y {fmt(credito)} fiado)\n"
         f"• Gastaste {fmt(gastos)} · ganancia estimada {fmt(margen)}")
    if por_prod:
        k = max(por_prod, key=por_prod.get)  # type: ignore[arg-type]
        t += f"\n• Lo más vendido: {est['inventario'][k]['nombre']} ({por_prod[k]})"
    deudores = sorted(est["fiados"].items(), key=lambda x: -x[1])
    if deudores:
        t += f"\n\n🧾 Te deben {fmt(sum(v for _, v in deudores))}:\n" + "\n".join(f"• {c}: {fmt(v)}" for c, v in deudores)
    else:
        t += "\n\n🧾 Nadie te debe. ¡Bien!"
    bajos = [f"{p['nombre']} ({p['stock']})" for p in est["inventario"].values() if p["stock"] <= p["minimo"]]
    if bajos:
        t += f"\n\n⚠️ Por reponer: {', '.join(bajos)}"
    return t
