from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.json_schema import models_json_schema

Agente = Literal["percepcion", "orquestador", "validador", "persistencia"]
EstadoEjecucion = Literal["en_curso", "ok", "omitido", "error"]


class TokensEjecucion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entrada: int = Field(ge=0)
    salida: int = Field(ge=0)


class PayloadEjecucion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    tienda: str = Field(min_length=1, max_length=20)
    agente: Agente
    modelo: str | None
    ms: int = Field(ge=0)
    tokens: TokensEjecucion | None
    estado: EstadoEjecucion
    resumen: str = Field(max_length=300)
    paso: int = Field(ge=0)
    ts: int = Field(ge=0)


class EjecucionInicio(BaseModel):
    id: int = Field(ge=0)
    event: Literal["ejecucion.inicio"]
    data: PayloadEjecucion


class EjecucionPaso(BaseModel):
    id: int = Field(ge=0)
    event: Literal["ejecucion.paso"]
    data: PayloadEjecucion


class EjecucionFin(BaseModel):
    id: int = Field(ge=0)
    event: Literal["ejecucion.fin"]
    data: PayloadEjecucion


MODELOS_EVENTO = (EjecucionInicio, EjecucionPaso, EjecucionFin)


def agregar_componentes(esquema: dict[str, Any]) -> None:
    _, definiciones = models_json_schema([(m, "validation") for m in MODELOS_EVENTO], ref_template="#/components/schemas/{model}")
    esquema.setdefault("components", {}).setdefault("schemas", {}).update(definiciones["$defs"])
