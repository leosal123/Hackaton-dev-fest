from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints, field_validator

ClaveIdempotencia = Annotated[str, StringConstraints(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]


class SaludRespuesta(BaseModel):
    ok: bool
    gemini: bool
    modelo: str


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


class PerfilVista(BaseModel):
    etapa: str | None
    rubro: str | None
    rubro_nombre: str | None
    nombre: str | None


class Producto(BaseModel):
    nombre: str
    unidad: str
    precio: float
    costo: float
    stock: int
    minimo: int


class Movimiento(BaseModel):
    id: str
    ts: int
    origen: str
    tipo: str
    descripcion: str
    monto: float | None = None
    margen: float | None = None
    producto: str | None = None
    cantidad: int | None = None
    cliente: str | None = None


class Alerta(BaseModel):
    id: str
    ts: int
    texto: str


class MensajeChat(BaseModel):
    id: str
    ts: int
    rol: str
    tipo: str
    texto: str


class LlamadaTraza(BaseModel):
    nombre: str
    args: str


class Traza(BaseModel):
    id: str
    ts: int
    origen: str
    modelo: str
    ms: int
    intencion: str
    transcripcion: str
    llamadas: list[LlamadaTraza]
    descartadas: list[str]


class PanelVacio(BaseModel):
    vacio: Literal[True]


class PanelTienda(BaseModel):
    vacio: Literal[False]
    modo: Literal["dueno", "admin"]
    id: str
    simulada: bool
    perfil: PerfilVista
    telefono: str
    inventario: dict[str, Producto]
    fiados: dict[str, float]
    movimientos: list[Movimiento]
    alertas: list[Alerta]
    chat: list[MensajeChat]
    traza: list[Traza]
    ahora: int


PanelRespuesta = Annotated[PanelVacio | PanelTienda, Field(discriminator="vacio")]


class Kpis(BaseModel):
    ventas: float
    gastos: float
    margen: float
    por_cobrar: float


class FichaTienda(BaseModel):
    id: str
    nombre: str
    rubro: str | None
    rubro_nombre: str | None
    etapa: str | None
    telefono: str
    simulada: bool
    kpis: Kpis
    movimientos: int
    productos: int
    stock_bajo: int
    ultima: int
    creado: int


class TotalesTiendas(BaseModel):
    tiendas: int
    simuladas: int
    ventas_hoy: float
    movimientos: int


class ConfigTiendas(BaseModel):
    registro_abierto: bool
    cuota_dia: int
    max_tiendas: int


class TiendasRespuesta(BaseModel):
    tiendas: list[FichaTienda]
    totales: TotalesTiendas
    config: ConfigTiendas
    ahora: int


class DatosAjustarStock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    producto: str = Field(min_length=1, max_length=40)
    stock: StrictInt = Field(ge=0, le=10_000)


class DatosRegistrarAbono(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cliente: str = Field(min_length=1, max_length=40)
    monto: Annotated[float, Field(strict=True, gt=0, le=1_000_000, allow_inf_nan=False)]

    @field_validator("monto")
    @classmethod
    def _monto_con_centimos(cls, v: float) -> float:
        n = round(v, 2)
        if n <= 0:
            raise ValueError("El monto debe ser al menos 0.01")
        return n


class ComandoAjustarStock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["ajustar_stock"]
    datos: DatosAjustarStock
    idempotency_key: ClaveIdempotencia

    def a_operacion(self) -> dict[str, Any]:
        return {"tipo": "ajuste", "producto": self.datos.producto, "cantidad": self.datos.stock}


class ComandoRegistrarAbono(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["registrar_abono"]
    datos: DatosRegistrarAbono
    idempotency_key: ClaveIdempotencia

    def a_operacion(self) -> dict[str, Any]:
        return {"tipo": "abono", "cliente": self.datos.cliente, "monto": self.datos.monto}


Comando = Annotated[ComandoAjustarStock | ComandoRegistrarAbono, Field(discriminator="tipo")]


class ErrorRespuesta(BaseModel):
    detail: str
