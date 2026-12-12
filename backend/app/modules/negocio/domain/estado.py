from __future__ import annotations

import json
from typing import Any

from app.modules.negocio.domain.formato import nuevo_id
from app.modules.negocio.domain.plantillas import PLANTILLAS
from app.modules.negocio.domain.resumen_diario import completar_acumulado
from app.shared.reloj import ahora_ms


def _perfil_vacio() -> dict[str, Any]:
    return {"etapa": None, "rubro": None, "nombre": None}


def estado_inicial(rubro: str | None = None) -> dict[str, Any]:
    inv = json.loads(json.dumps(PLANTILLAS.get(rubro or "", {})))
    est = {"inventario": inv, "fiados": {}, "movimientos": [], "alertas": [], "vistos": [], "mensajes_en_proceso": {}, "pendiente": None,
            "perfil": _perfil_vacio(), "chat": [], "traza": [], "panel_gen": 0, "mcp_gen": 0,
            "uso": {"dia": "", "n": 0}, "funciones": {}, "funciones_rev": 0, "propuestas_dia": {"dia": "", "n": 0},
            "pendiente_reinicio": None, "claves_idempotencia": [], "creado": ahora_ms()}
    completar_acumulado(est)
    return est


def normalizar(est: dict[str, Any]) -> dict[str, Any]:
    """Rellena campos que no existían en documentos guardados con versiones anteriores."""
    est.setdefault("perfil", _perfil_vacio())
    est.setdefault("chat", [])
    est.setdefault("traza", [])
    est.setdefault("panel_gen", 0)
    est.setdefault("mcp_gen", 0)
    est.setdefault("funciones", {})
    est.setdefault("funciones_rev", 0)
    est.setdefault("propuestas_dia", {"dia": "", "n": 0})
    est.setdefault("uso", {"dia": "", "n": 0})
    est.setdefault("creado", ahora_ms())
    for k in ("inventario", "fiados", "mensajes_en_proceso"):
        est.setdefault(k, {})
    for k in ("movimientos", "alertas", "vistos"):
        est.setdefault(k, [])
    completar_acumulado(est)
    est.setdefault("pendiente", None)
    est.setdefault("pendiente_reinicio", None)  # ms del último /reiniciar a la espera de confirmación
    est.setdefault("claves_idempotencia", [])
    return est


def aplicar_rubro(est: dict[str, Any], rubro: str) -> None:
    """Empieza de cero con el catálogo del rubro elegido (conserva el historial de chat)."""
    nuevo = estado_inicial(rubro)
    for k in ("inventario", "fiados", "movimientos", "movimientos_descartados", "alertas", "pendiente", "mensajes_en_proceso"):
        est[k] = nuevo[k]
    est["perfil"] = {"etapa": "nombre", "rubro": rubro, "nombre": None}


def reiniciar(est: dict[str, Any]) -> None:
    nuevo = estado_inicial()
    for k in ("inventario", "fiados", "movimientos", "movimientos_descartados", "alertas", "pendiente", "pendiente_reinicio", "perfil", "traza", "mensajes_en_proceso",
              "funciones", "funciones_rev", "propuestas_dia"):
        est[k] = nuevo[k]


def log_chat(est: dict[str, Any], rol: str, texto: str, tipo: str = "texto") -> None:
    """Espejo de la conversación para el panel en vivo (lo más nuevo primero, máx. 40)."""
    est["chat"].insert(0, {"id": nuevo_id(), "ts": ahora_ms(), "rol": rol, "tipo": tipo, "texto": str(texto)[:900]})
    del est["chat"][40:]


def log_traza(est: dict[str, Any], r: dict[str, Any], origen: str) -> None:
    """Qué hicieron los agentes con el último mensaje (para mostrarlo en el panel en vivo)."""
    llamadas = [{"nombre": c["nombre"], "args": json.dumps(c["args"], ensure_ascii=False, default=str)[:240]}
                for c in r.get("llamadas", [])[:10]]
    est["traza"].insert(0, {"id": nuevo_id(), "ts": ahora_ms(), "origen": origen, "modelo": r.get("modelo", ""),
                            "ms": r.get("ms", 0), "intencion": r.get("intencion", ""),
                            "transcripcion": str(r.get("transcripcion", ""))[:400], "llamadas": llamadas,
                            "descartadas": [str(d)[:100] for d in r.get("descartadas", [])[:5]],
                            "operaciones_guardadas": r.get("operaciones_guardadas")})
    del est["traza"][8:]
