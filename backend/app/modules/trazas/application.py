from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable

from app import config
from app.modules.trazas.domain.eventos import (
    EjecucionFin,
    EjecucionInicio,
    EjecucionPaso,
    EventoEjecucion,
    Herramienta,
    PayloadFin,
    PayloadInicio,
    PayloadPaso,
    TokensEjecucion,
    agregar_componentes,
)
from app.modules.trazas.domain.repositorio import RepositorioTrazas
from app.modules.trazas.infrastructure import sse
from app.modules.trazas.infrastructure.repo_firestore import RepoTrazasFirestore
from app.modules.trazas.infrastructure.repo_local import RepoTrazasLocal

__all__ = [
    "EjecucionFin", "EjecucionInicio", "EjecucionPaso", "EventoEjecucion", "Herramienta", "PayloadFin", "PayloadInicio",
    "PayloadPaso", "TokensEjecucion", "agregar_componentes", "desde_ultimas", "finalizar", "iniciar", "leer_eventos", "paso", "transmitir",
]

USAR_FIRESTORE = config.ajustes().gemmype_store.lower() == "firestore"
_local = RepoTrazasLocal()
_firestore = RepoTrazasFirestore()


def _repo() -> RepositorioTrazas:
    return _firestore if USAR_FIRESTORE else _local


def iniciar(payload: PayloadInicio) -> int:
    return _repo().iniciar(payload)


def paso(payload: PayloadPaso) -> int:
    return _repo().paso(payload)


def finalizar(payload: PayloadFin) -> int:
    return _repo().finalizar(payload)


def desde_ultimas(tienda: str, n: int) -> int:
    return _repo().desde_ultimas(tienda, n)


def leer_eventos(tienda: str, desde_id: int, limite: int) -> list[EventoEjecucion]:
    return _repo().leer_eventos(tienda, desde_id, limite)


def transmitir(tienda: str, cursor: int, vigente: Callable[[], Awaitable[bool]]) -> AsyncIterator[str]:
    return sse.iterar(tienda, cursor, leer_eventos, vigente)
