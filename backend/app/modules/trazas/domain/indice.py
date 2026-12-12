from __future__ import annotations

from typing import Any

RETENCION_EJECUCIONES = 50


def nuevo_indice() -> dict[str, Any]:
    return {"seq": 0, "ejecuciones": []}


def asignar(indice: dict[str, Any], id_ejecucion: str) -> tuple[int, list[int]]:
    seq = indice["seq"] + 1
    indice["seq"] = seq
    ejecuciones = indice["ejecuciones"]
    actual = next((e for e in ejecuciones if e["id"] == id_ejecucion), None)
    if actual is None:
        actual = {"id": id_ejecucion, "seqs": []}
        ejecuciones.append(actual)
    actual["seqs"].append(seq)
    descartados: list[int] = []
    while len(ejecuciones) > RETENCION_EJECUCIONES:
        descartados.extend(ejecuciones.pop(0)["seqs"])
    return seq, descartados


def desde_ultimas(indice: dict[str, Any], n: int) -> int:
    if n <= 0:
        return int(indice["seq"])
    ejecuciones = indice["ejecuciones"]
    if len(ejecuciones) < n:
        return 0
    return min(min(e["seqs"]) for e in ejecuciones[-n:]) - 1
