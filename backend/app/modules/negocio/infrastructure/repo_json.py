from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Callable
from typing import Any

from app import config
from app.modules.negocio.domain.estado import estado_inicial, normalizar
from app.modules.negocio.domain.repositorio import Repositorio

RUTA = config.ajustes().gemmype_data


def _leer() -> dict[str, Any]:
    try:
        return json.loads(RUTA.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def _escribir(todo: dict[str, Any]) -> None:
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    tmp = RUTA.with_name(f".{RUTA.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(todo, ensure_ascii=False), encoding="utf-8")
    for intento in range(6):
        try:
            os.replace(tmp, RUTA)
            return
        except PermissionError:
            if intento == 5:
                raise
            time.sleep(0.005 * (2**intento))


class RepoJson(Repositorio):
    def __init__(self) -> None:
        self._lock = threading.Lock()

    def leer(self, numero: str) -> dict[str, Any] | None:
        # En Windows un lector abierto impide el reemplazo atómico del archivo.
        with self._lock:
            est = _leer().get(numero)
        return normalizar(est) if est else None

    def contar(self) -> int:
        with self._lock:
            return len(_leer())

    def listar(self, limite: int = 200) -> list[tuple[str, dict[str, Any]]]:
        with self._lock:
            todo = _leer()
        return [(k, normalizar(v)) for k, v in list(todo.items())[:limite]]

    def transaccion(self, numero: str, fn: Callable[[dict[str, Any]], Any]) -> tuple[Any, bool]:
        with self._lock:
            todo = _leer()
            nueva = numero not in todo
            est = normalizar(todo.get(numero) or estado_inicial())
            res = fn(est)
            todo[numero] = est
            _escribir(todo)
            return res, nueva

    def eliminar(self, numero: str) -> None:
        with self._lock:
            todo = _leer()
            todo.pop(numero, None)
            _escribir(todo)
