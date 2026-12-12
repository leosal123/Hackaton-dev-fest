from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from app import config


def ahora_ms() -> int:
    return int(time.time() * 1000)


# Cloud Run corre en UTC: sin esto «hoy» se reiniciaría a las 7 p. m. en Perú. Perú no tiene horario de verano.
ZONA = timezone(timedelta(hours=float(config.ajustes().tz_offset_horas or -5)))


def es_hoy(ts_ms: int) -> bool:
    return datetime.fromtimestamp(ts_ms / 1000, ZONA).date() == datetime.now(ZONA).date()
