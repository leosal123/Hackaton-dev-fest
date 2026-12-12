from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class LlamadaModelo(BaseModel):
    nombre: str
    args: dict[str, Any]


class AccionConfirmacion(BaseModel):
    tipo: str
    cantidad: int
    cliente: str | None


class OpcionConfirmacion(BaseModel):
    etiqueta: str
    producto: str


class Confirmacion(BaseModel):
    pregunta: str
    accion: AccionConfirmacion
    opciones: list[OpcionConfirmacion]


class ItemBoleta(BaseModel):
    producto: str
    cantidad: int
    costo_unit: float | None = None


class Boleta(BaseModel):
    comercio: str
    total: float
    resumen: str
    sugerencia: str
    items: list[ItemBoleta]


class MensajeRespuesta(BaseModel):
    respuesta: str
    intencion: str
    transcripcion: str
    confirmacion: Confirmacion | None
    boleta: Boleta | None
    operaciones: list[dict[str, Any]]
    descartadas: list[str]
    llamadas: list[LlamadaModelo]
    modelo: str
    ms: int
