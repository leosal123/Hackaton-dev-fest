from __future__ import annotations

from abc import ABC, abstractmethod

from app.modules.trazas.domain.eventos import EventoEjecucion, PayloadFin, PayloadInicio, PayloadPaso


class RepositorioTrazas(ABC):
    def iniciar(self, payload: PayloadInicio) -> int:
        return self._agregar("ejecucion.inicio", payload)

    def paso(self, payload: PayloadPaso) -> int:
        return self._agregar("ejecucion.paso", payload)

    def finalizar(self, payload: PayloadFin) -> int:
        return self._agregar("ejecucion.fin", payload)

    def leer_eventos(self, tienda: str, desde_id: int, limite: int) -> list[EventoEjecucion]:
        if limite <= 0:
            return []
        return self._leer(tienda, desde_id, limite)

    @abstractmethod
    def _agregar(self, evento: str, payload: PayloadInicio | PayloadPaso | PayloadFin) -> int: ...

    @abstractmethod
    def _leer(self, tienda: str, desde_id: int, limite: int) -> list[EventoEjecucion]: ...
