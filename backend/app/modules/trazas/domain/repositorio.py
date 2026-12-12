from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Any

from app.modules.trazas.domain import indice
from app.modules.trazas.domain.eventos import EventoEjecucion, PayloadFin, PayloadInicio, PayloadPaso

FORMATO_TIENDA = re.compile(r"[0-9a-f]{12}")
LIMITE_MAXIMO = 500


def _tienda_valida(tienda: str) -> str:
    if not FORMATO_TIENDA.fullmatch(tienda):
        raise ValueError("tienda debe ser el id público: 12 caracteres hexadecimales en minúscula")
    return tienda


def _payload_valido[P: (PayloadInicio, PayloadPaso, PayloadFin)](payload: P, tipo: type[P]) -> P:
    if not isinstance(payload, tipo):
        raise TypeError(f"se esperaba {tipo.__name__} y llegó {type(payload).__name__}")
    _tienda_valida(payload.tienda)
    return payload


class RepositorioTrazas(ABC):
    def iniciar(self, payload: PayloadInicio) -> int:
        return self._agregar("ejecucion.inicio", _payload_valido(payload, PayloadInicio))

    def paso(self, payload: PayloadPaso) -> int:
        return self._agregar("ejecucion.paso", _payload_valido(payload, PayloadPaso))

    def finalizar(self, payload: PayloadFin) -> int:
        return self._agregar("ejecucion.fin", _payload_valido(payload, PayloadFin))

    def leer_eventos(self, tienda: str, desde_id: int, limite: int) -> list[EventoEjecucion]:
        _tienda_valida(tienda)
        if limite <= 0:
            return []
        return self._leer(tienda, max(desde_id, 0), min(limite, LIMITE_MAXIMO))

    def desde_ultimas(self, tienda: str, n: int) -> int:
        return indice.desde_ultimas(self._leer_indice(_tienda_valida(tienda)), n)

    @abstractmethod
    def _leer_indice(self, tienda: str) -> dict[str, Any]: ...

    @abstractmethod
    def _agregar(self, evento: str, payload: PayloadInicio | PayloadPaso | PayloadFin) -> int: ...

    @abstractmethod
    def _leer(self, tienda: str, desde_id: int, limite: int) -> list[EventoEjecucion]: ...
