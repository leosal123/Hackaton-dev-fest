from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

from app import config
from app.modules.trazas.domain.eventos import EventoEjecucion, PayloadFin, PayloadInicio, PayloadPaso, adaptador_evento
from app.modules.trazas.domain.indice import asignar, nuevo_indice
from app.modules.trazas.domain.repositorio import RepositorioTrazas


def ruta_por_defecto() -> Path:
    return config.ajustes().gemmype_data.parent / "trazas.json"


RUTA = ruta_por_defecto()


def _leer_todo() -> dict[str, Any]:
    try:
        return json.loads(RUTA.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def _escribir_todo(todo: dict[str, Any]) -> None:
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    tmp = RUTA.with_suffix(".tmp")
    tmp.write_text(json.dumps(todo, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, RUTA)


class RepoTrazasLocal(RepositorioTrazas):
    def __init__(self) -> None:
        self._lock = threading.Lock()

    def _leer_indice(self, tienda: str) -> dict[str, Any]:
        return _leer_todo().get(tienda, {}).get("indice", nuevo_indice())

    def _agregar(self, evento: str, payload: PayloadInicio | PayloadPaso | PayloadFin) -> int:
        with self._lock:
            todo = _leer_todo()
            tienda = todo.setdefault(payload.tienda, {"indice": nuevo_indice(), "eventos": {}})
            seq, descartados = asignar(tienda["indice"], payload.id)
            tienda["eventos"][str(seq)] = {"id": seq, "event": evento, "data": payload.model_dump(mode="json")}
            for s in descartados:
                tienda["eventos"].pop(str(s), None)
            _escribir_todo(todo)
            return seq

    def _leer(self, tienda: str, desde_id: int, limite: int) -> list[EventoEjecucion]:
        eventos = _leer_todo().get(tienda, {}).get("eventos", {})
        nuevos = sorted((e for e in eventos.values() if e["id"] > desde_id), key=lambda e: e["id"])
        adaptador = adaptador_evento()
        return [adaptador.validate_python(e) for e in nuevos[:limite]]
