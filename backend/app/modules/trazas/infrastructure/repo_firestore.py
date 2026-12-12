from __future__ import annotations

from typing import Any

from app.modules.trazas.domain.eventos import EventoEjecucion, PayloadFin, PayloadInicio, PayloadPaso, adaptador_evento
from app.modules.trazas.domain.indice import asignar, nuevo_indice
from app.modules.trazas.domain.repositorio import RepositorioTrazas


def escribir_evento(tx: Any, ref: Any, evento: str, payload: PayloadInicio | PayloadPaso | PayloadFin) -> int:
    snap = ref.get(transaction=tx)
    indice = snap.to_dict() if snap.exists else nuevo_indice()
    seq, descartados = asignar(indice, payload.id)
    eventos = ref.collection("eventos")
    tx.set(ref, indice)
    tx.set(eventos.document(str(seq)), {"id": seq, "event": evento, "data": payload.model_dump(mode="json")})
    for s in descartados:
        tx.delete(eventos.document(str(s)))
    return seq


class RepoTrazasFirestore(RepositorioTrazas):
    def __init__(self) -> None:
        self._db: Any = None

    def _cliente(self) -> Any:
        from google.cloud import firestore

        if self._db is None:
            self._db = firestore.Client()
        return self._db

    def _ref(self, tienda: str) -> Any:
        return self._cliente().collection("trazas").document(tienda)

    def _leer_indice(self, tienda: str) -> dict[str, Any]:
        snap = self._ref(tienda).get()
        return snap.to_dict() if snap.exists else nuevo_indice()

    def _agregar(self, evento: str, payload: PayloadInicio | PayloadPaso | PayloadFin) -> int:
        from google.cloud import firestore

        ref = self._ref(payload.tienda)

        @firestore.transactional
        def ejecutar(tx: Any) -> int:
            return escribir_evento(tx, ref, evento, payload)

        return int(ejecutar(self._cliente().transaction()))

    def _leer(self, tienda: str, desde_id: int, limite: int) -> list[EventoEjecucion]:
        from google.cloud.firestore import FieldFilter

        consulta = self._ref(tienda).collection("eventos").where(filter=FieldFilter("id", ">", desde_id)).order_by("id").limit(limite)
        adaptador = adaptador_evento()
        return [adaptador.validate_python(d.to_dict()) for d in consulta.stream()]
