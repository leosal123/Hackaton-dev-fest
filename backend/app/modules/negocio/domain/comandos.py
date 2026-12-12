import hashlib
import json
from typing import Any

CLAVES_IDEMPOTENCIA_MAX = 100


class ComandoDuplicado(Exception):
    pass


class ClaveReutilizada(Exception):
    pass


class RecursoInexistente(Exception):
    pass


class ComandoSinEfecto(Exception):
    pass


def huella_operacion(op: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(op, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

