from __future__ import annotations

import asyncio
import hashlib
from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Any

from fastapi import BackgroundTasks
from google.api_core.exceptions import AlreadyExists
from google.cloud import tasks_v2

from app.modules.cola.domain.contratos import Cola, MensajeTarea

Procesador = Callable[[dict[str, Any]], Awaitable[None]]


class InlineCola(Cola):
    def __init__(self, fondo: BackgroundTasks, procesar: Procesador) -> None:
        self.fondo = fondo
        self.procesar = procesar
        self.ids: set[str] = set()

    async def encolar(self, tarea: MensajeTarea) -> None:
        mid = tarea.mensaje["id"]
        if mid not in self.ids:
            self.ids.add(mid)
            self.fondo.add_task(self.procesar, tarea.mensaje)


@lru_cache(maxsize=1)
def cliente_cloud() -> tasks_v2.CloudTasksClient:
    return tasks_v2.CloudTasksClient()


class CloudTasksCola(Cola):
    def __init__(self, proyecto: str, region: str, cola: str, audiencia: str, cuenta: str, cliente: Any = None) -> None:
        self.proyecto = proyecto
        self.region = region
        self.cola = cola
        self.audiencia = audiencia
        self.cuenta = cuenta
        self.cliente = cliente

    def _crear(self, tarea: MensajeTarea) -> None:
        cliente = self.cliente if self.cliente is not None else cliente_cloud()
        padre = cliente.queue_path(self.proyecto, self.region, self.cola)
        clave = hashlib.sha256(tarea.mensaje["id"].encode()).hexdigest()
        solicitud = {
            "parent": padre,
            "task": {
                "name": f"{padre}/tasks/wa-{clave}",
                "http_request": {
                    "http_method": tasks_v2.HttpMethod.POST,
                    "url": f"{self.audiencia}/internal/tareas/procesar",
                    "headers": {"Content-Type": "application/json"},
                    "body": tarea.model_dump_json().encode(),
                    "oidc_token": {"service_account_email": self.cuenta, "audience": self.audiencia},
                },
                "dispatch_deadline": {"seconds": 180},
            },
        }
        try:
            cliente.create_task(request=solicitud, retry=None, timeout=4.0)
        except AlreadyExists:
            return

    async def encolar(self, tarea: MensajeTarea) -> None:
        await asyncio.to_thread(self._crear, tarea)
