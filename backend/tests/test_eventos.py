import pytest
from pydantic import ValidationError

import eventos

BASE = {"id": "ej-1", "tienda": "a1b2c3d4e5f6", "agente": "percepcion", "modelo": "gemini-flash", "ms": 120,
        "tokens": {"entrada": 10, "salida": 5}, "estado": "ok", "resumen": "Audio transcrito", "paso": 1, "ts": 1_700_000_000_000}


def test_payload_valido_con_modelo_y_tokens():
    p = eventos.PayloadEjecucion.model_validate(BASE)
    assert p.agente == "percepcion" and p.tokens.entrada == 10


def test_agente_determinista_no_tiene_modelo_ni_tokens():
    p = eventos.PayloadEjecucion.model_validate({**BASE, "agente": "validador", "modelo": None, "tokens": None})
    assert p.modelo is None and p.tokens is None


@pytest.mark.parametrize("agente", ["percepcion", "orquestador", "validador", "persistencia"])
def test_agentes_permitidos(agente):
    assert eventos.PayloadEjecucion.model_validate({**BASE, "agente": agente}).agente == agente


@pytest.mark.parametrize("estado", ["en_curso", "ok", "omitido", "error"])
def test_estados_permitidos(estado):
    assert eventos.PayloadEjecucion.model_validate({**BASE, "estado": estado}).estado == estado


@pytest.mark.parametrize("cambio", [
    {"agente": "otro"}, {"estado": "listo"}, {"ms": -1}, {"paso": -1}, {"tokens": {"entrada": 1}}, {"tokens": {"entrada": -1, "salida": 0}},
    {"telefono": "51900000001"}, {"resumen": "x" * 301},
])
def test_payload_invalido(cambio):
    with pytest.raises(ValidationError):
        eventos.PayloadEjecucion.model_validate({**BASE, **cambio})


def test_el_payload_no_tiene_campo_telefono():
    assert "telefono" not in eventos.PayloadEjecucion.model_fields and "numero" not in eventos.PayloadEjecucion.model_fields


@pytest.mark.parametrize("modelo,nombre", [(eventos.EjecucionInicio, "ejecucion.inicio"), (eventos.EjecucionPaso, "ejecucion.paso"), (eventos.EjecucionFin, "ejecucion.fin")])
def test_eventos_sse_llevan_id_monotonico_nombre_y_payload(modelo, nombre):
    e = modelo.model_validate({"id": 7, "event": nombre, "data": BASE})
    assert e.id == 7 and e.event == nombre and e.data.id == "ej-1"
    with pytest.raises(ValidationError):
        modelo.model_validate({"id": 7, "event": "otro", "data": BASE})
    with pytest.raises(ValidationError):
        modelo.model_validate({"id": -1, "event": nombre, "data": BASE})
