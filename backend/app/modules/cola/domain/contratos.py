from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator


class MensajeTarea(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mensaje: dict[str, Any]

    @field_validator("mensaje")
    @classmethod
    def identidad(cls, mensaje: dict[str, Any]) -> dict[str, Any]:
        mid, numero = mensaje.get("id"), mensaje.get("from")
        if not isinstance(mid, str) or not mid.strip() or len(mid) > 512:
            raise ValueError("id de mensaje invalido")
        if not isinstance(numero, str) or not numero.isascii() or not numero.isdigit() or len(numero) > 20:
            raise ValueError("remitente invalido")
        return mensaje


class Cola(ABC):
    @abstractmethod
    async def encolar(self, tarea: MensajeTarea) -> None: ...


class ColaNoDisponible(Exception):
    pass
