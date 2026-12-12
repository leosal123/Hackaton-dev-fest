from __future__ import annotations

from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator
from pydantic.json_schema import models_json_schema

AgentePaso = Literal["percepcion", "orquestador", "validador", "persistencia"]
EstadoPaso = Literal["en_curso", "ok", "omitido", "error"]
NombreHerramienta = Literal[
    "registrar_venta", "registrar_fiado", "registrar_abono", "registrar_compra", "registrar_gasto", "ajustar_stock",
    "crear_producto", "consultar_tipo_boleta", "pedir_confirmacion", "responder", "desconocida",
]
EstadoHerramienta = Literal["propuesta", "aceptada", "descartada"]
MotivoDescarte = Literal[
    "fuera_de_catalogo", "cantidad_invalida", "monto_invalido", "datos_incompletos", "herramienta_desconocida", "limite_excedido",
]
MAX_HERRAMIENTAS = 50


class TokensEjecucion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entrada: int = Field(ge=0)
    salida: int = Field(ge=0)


class Herramienta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: NombreHerramienta
    estado: EstadoHerramienta
    motivo: MotivoDescarte | None

    @model_validator(mode="after")
    def _motivo_solo_si_descartada(self) -> Self:
        if (self.estado == "descartada") != (self.motivo is not None):
            raise ValueError("motivo es obligatorio si y solo si la herramienta fue descartada")
        return self


class _Encabezado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    tienda: str = Field(min_length=1, max_length=20)
    resumen: str = Field(max_length=300)
    ts: int = Field(ge=0)


class PayloadInicio(_Encabezado):
    agente: Literal[None]
    modelo: Literal[None]
    ms: Literal[0]
    tokens: Literal[None]
    estado: Literal["en_curso"]
    paso: Literal[0]
    herramientas: Literal[None]


class PayloadFin(_Encabezado):
    agente: Literal[None]
    modelo: Literal[None]
    ms: int = Field(ge=0)
    tokens: TokensEjecucion
    estado: Literal["ok", "error"]
    paso: Literal[0]
    herramientas: Literal[None]


class PayloadPaso(_Encabezado):
    agente: AgentePaso
    modelo: str | None
    ms: int = Field(ge=0)
    tokens: TokensEjecucion | None
    estado: EstadoPaso
    paso: int = Field(ge=1)
    herramientas: list[Herramienta] | None = Field(max_length=MAX_HERRAMIENTAS)

    @model_validator(mode="after")
    def _invariantes(self) -> Self:
        usa_modelo = self.agente in ("percepcion", "orquestador")
        usa_herramientas = self.agente in ("orquestador", "validador")
        if usa_modelo != (self.modelo is not None):
            raise ValueError("modelo es obligatorio en percepcion y orquestador, y null en los agentes deterministas")
        if not usa_modelo and self.tokens is not None:
            raise ValueError("los agentes deterministas no consumen tokens")
        if self.estado == "en_curso" and not (usa_modelo and self.ms == 0 and self.tokens is None):
            raise ValueError("en_curso solo lo emiten percepcion y orquestador, con ms=0 y tokens=null")
        if self.estado == "omitido" and self.agente != "persistencia":
            raise ValueError("omitido solo aplica a persistencia")
        if (self.herramientas is not None) != (usa_herramientas and self.estado == "ok"):
            raise ValueError("herramientas solo viene en el cierre ok de orquestador y validador")
        if self.herramientas:
            estados = {h.estado for h in self.herramientas}
            if self.agente == "orquestador" and estados != {"propuesta"}:
                raise ValueError("el orquestador solo emite herramientas en estado propuesta")
            if self.agente == "validador" and "propuesta" in estados:
                raise ValueError("el validador emite veredictos: aceptada o descartada")
        return self


class EjecucionInicio(BaseModel):
    id: int = Field(ge=0)
    event: Literal["ejecucion.inicio"]
    data: PayloadInicio


class EjecucionPaso(BaseModel):
    id: int = Field(ge=0)
    event: Literal["ejecucion.paso"]
    data: PayloadPaso


class EjecucionFin(BaseModel):
    id: int = Field(ge=0)
    event: Literal["ejecucion.fin"]
    data: PayloadFin


MODELOS_EVENTO = (EjecucionInicio, EjecucionPaso, EjecucionFin)
EventoEjecucion = Annotated[EjecucionInicio | EjecucionPaso | EjecucionFin, Field(discriminator="event")]


def adaptador_evento() -> TypeAdapter[Any]:
    return TypeAdapter(EventoEjecucion)


def agregar_componentes(esquema: dict[str, Any]) -> None:
    _, definiciones = models_json_schema([(m, "validation") for m in MODELOS_EVENTO], ref_template="#/components/schemas/{model}")
    esquema.setdefault("components", {}).setdefault("schemas", {}).update(definiciones["$defs"])
