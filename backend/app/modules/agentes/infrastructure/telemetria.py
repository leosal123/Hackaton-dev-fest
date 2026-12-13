from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from app.modules.trazas import application as trazas

log = logging.getLogger("gemmype.trazas.adk")


@dataclass
class Medicion:
    modelo: str
    paso: int
    inicio: float = field(default_factory=time.perf_counter)
    entrada: int = 0
    salida: int = 0
    con_tokens: bool = False
    llamadas: int = 0
    herramientas_ms: int = 0
    herramientas_inicio: dict[str, float] = field(default_factory=dict)


class Seguimiento:
    def __init__(self, tienda: str | None = None, id_ejecucion: str | None = None) -> None:
        self.tienda = tienda
        self.id = id_ejecucion or uuid4().hex
        self.inicio = time.perf_counter()
        self.numero = 0
        self.activos: dict[str, Medicion] = {}
        self.entrada = self.salida = 0
        self.iniciado = self.finalizado = False
        self.modelo_efectivo: str | None = None

    def encabezado(self, resumen: str) -> dict[str, Any]:
        return {"id": self.id, "tienda": self.tienda, "resumen": resumen[:300], "ts": int(time.time() * 1000)}

    async def _guardar(self, funcion: Any, modelo_payload: Any, **datos: Any) -> None:
        if self.tienda is None:
            return
        try:
            await asyncio.to_thread(funcion, modelo_payload(**datos))
        except Exception:
            log.exception("No se pudo registrar evento de ejecucion %s", self.id)

    async def iniciar(self) -> None:
        if self.iniciado:
            return
        self.iniciado = True
        await self._guardar(trazas.iniciar, trazas.PayloadInicio, **self.encabezado("Entrada recibida"),
                            agente=None, modelo=None, ms=0, tokens=None, estado="en_curso", paso=0, herramientas=None)

    async def antes_modelo(self, agente: str, modelo: str) -> None:
        if agente not in self.activos:
            self.numero += 1
            med = Medicion(modelo, self.numero)
            self.activos[agente] = med
            await self._guardar(trazas.paso, trazas.PayloadPaso, **self.encabezado("Invocacion del modelo"),
                                agente=agente, modelo=modelo, ms=0, tokens=None, estado="en_curso", paso=med.paso, herramientas=None)
        self.activos[agente].llamadas += 1

    def despues_modelo(self, agente: str, usage: Any, modelo: str | None = None) -> None:
        med = self.activos[agente]
        if modelo:
            med.modelo = modelo
            if agente == "orquestador":
                self.modelo_efectivo = modelo
        if usage is not None:
            entrada = usage.prompt_token_count
            salida = usage.candidates_token_count
            if entrada is not None or salida is not None:
                med.con_tokens = True
                med.entrada += max(0, entrada or 0)
                med.salida += max(0, salida or 0)
                self.entrada += max(0, entrada or 0)
                self.salida += max(0, salida or 0)

    def antes_tool(self, agente: str, clave: str) -> None:
        self.activos[agente].herramientas_inicio[clave] = time.perf_counter()

    def despues_tool(self, agente: str, clave: str) -> None:
        med = self.activos[agente]
        inicio = med.herramientas_inicio.pop(clave, None)
        if inicio is not None:
            med.herramientas_ms += round((time.perf_counter() - inicio) * 1000)

    async def cerrar_modelo(self, agente: str, herramientas: list[dict[str, Any]] | None = None, estado: str = "ok") -> None:
        med = self.activos.pop(agente, None)
        if med is None:
            return
        tokens = {"entrada": med.entrada, "salida": med.salida} if med.con_tokens else None
        resumen = f"{med.llamadas} llamadas al modelo; herramientas: {med.herramientas_ms} ms"
        await self._guardar(trazas.paso, trazas.PayloadPaso, **self.encabezado(resumen), agente=agente,
                            modelo=med.modelo, ms=round((time.perf_counter() - med.inicio) * 1000), tokens=tokens,
                            estado=estado, paso=med.paso, herramientas=herramientas if estado == "ok" else None)

    async def determinista(self, agente: str, inicio: float, estado: str, resumen: str, herramientas: list[dict[str, Any]] | None = None) -> None:
        self.numero += 1
        await self._guardar(trazas.paso, trazas.PayloadPaso, **self.encabezado(resumen), agente=agente, modelo=None,
                            ms=round((time.perf_counter() - inicio) * 1000), tokens=None, estado=estado,
                            paso=self.numero, herramientas=herramientas)

    async def finalizar(self, estado: str) -> None:
        if self.finalizado:
            return
        self.finalizado = True
        for agente in list(self.activos):
            await self.cerrar_modelo(agente, estado="error")
        await self._guardar(trazas.finalizar, trazas.PayloadFin, **self.encabezado("Ejecucion finalizada"), agente=None, modelo=None,
                            ms=round((time.perf_counter() - self.inicio) * 1000), tokens={"entrada": self.entrada, "salida": self.salida},
                            estado=estado, paso=0, herramientas=None)
