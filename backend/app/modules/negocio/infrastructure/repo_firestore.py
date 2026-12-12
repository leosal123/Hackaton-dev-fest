from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.modules.negocio.domain.estado import estado_inicial, normalizar
from app.modules.negocio.domain.repositorio import Repositorio


class RepoFirestore(Repositorio):
    def __init__(self) -> None:
        self._db: Any = None

    def _cliente(self) -> Any:
        from google.cloud import firestore  # import diferido: solo se necesita en producción

        if self._db is None:
            self._db = firestore.Client()  # en Cloud Run usa la cuenta de servicio, sin claves en el código
        return self._db

    def _ref(self, numero: str) -> Any:
        return self._cliente().collection("negocios").document(numero)

    def leer(self, numero: str) -> dict[str, Any] | None:
        snap = self._ref(numero).get()
        return normalizar(snap.to_dict()) if snap.exists else None

    def contar(self) -> int:
        return int(self._cliente().collection("negocios").count().get()[0][0].value)

    def listar(self, limite: int = 200) -> list[tuple[str, dict[str, Any]]]:
        return [(d.id, normalizar(d.to_dict())) for d in self._cliente().collection("negocios").limit(limite).stream()]

    def transaccion(self, numero: str, fn: Callable[[dict[str, Any]], Any]) -> tuple[Any, bool]:
        """Un documento por dueño en negocios/{numero}; lectura-modificación-escritura transaccional."""
        from google.cloud import firestore

        ref = self._ref(numero)

        @firestore.transactional
        def ejecutar(tx: Any) -> Any:
            snap = ref.get(transaction=tx)
            creada[:] = [not snap.exists]
            est = normalizar(snap.to_dict()) if snap.exists else estado_inicial()
            res = fn(est)  # fn solo toca `est`, así que puede reintentarse sin efectos secundarios
            tx.set(ref, est)
            return res

        creada: list[bool] = []
        res = ejecutar(self._cliente().transaction())
        return res, bool(creada and creada[0])

    def eliminar(self, numero: str) -> None:
        self._ref(numero).delete()
