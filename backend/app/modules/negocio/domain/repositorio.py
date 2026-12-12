from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any


class Repositorio(ABC):
    @abstractmethod
    def leer(self, numero: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def contar(self) -> int: ...

    @abstractmethod
    def listar(self, limite: int = 200) -> list[tuple[str, dict[str, Any]]]: ...

    @abstractmethod
    def transaccion(self, numero: str, fn: Callable[[dict[str, Any]], Any]) -> tuple[Any, bool]: ...

    @abstractmethod
    def eliminar(self, numero: str) -> None: ...
