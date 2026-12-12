from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Awaitable, Callable

from app.modules.trazas.domain.eventos import EventoEjecucion

Leer = Callable[[str, int, int], list[EventoEjecucion]]
Comprobar = Callable[[], Awaitable[bool]]


def trama(evento: EventoEjecucion) -> str:
    return f"id: {evento.id}\nevent: {evento.event}\ndata: {evento.data.model_dump_json()}\n\n"


async def iterar(tienda: str, cursor: int, leer: Leer, vigente: Comprobar, *, intervalo: float = 1.0, latido: float = 15.0) -> AsyncIterator[str]:
    ultimo_envio = time.monotonic()
    while await vigente():
        eventos = await asyncio.to_thread(leer, tienda, cursor, 100)
        for evento in eventos:
            if evento.id > cursor:
                cursor = evento.id
                yield trama(evento)
                ultimo_envio = time.monotonic()
        if time.monotonic() - ultimo_envio >= latido:
            yield ": ping\n\n"
            ultimo_envio = time.monotonic()
        if len(eventos) < 100:
            await asyncio.sleep(intervalo)
