import copy

import pytest
from pydantic import ValidationError

from app.modules.agentes import application as agente
from app.modules.trazas.domain import eventos

ENCABEZADO = {"id": "ej-1", "tienda": "a1b2c3d4e5f6", "resumen": "Mensaje recibido", "ts": 1_700_000_000_000}
INICIO = {**ENCABEZADO, "agente": None, "modelo": None, "ms": 0, "tokens": None, "estado": "en_curso", "paso": 0, "herramientas": None}
FIN = {**ENCABEZADO, "agente": None, "modelo": None, "ms": 3100, "tokens": {"entrada": 1762, "salida": 156}, "estado": "ok", "paso": 0, "herramientas": None}
PASO = {**ENCABEZADO, "agente": "percepcion", "modelo": "gemini-flash", "ms": 1840, "tokens": {"entrada": 950, "salida": 60}, "estado": "ok", "paso": 1, "herramientas": None}
PROPUESTAS = [{"nombre": "registrar_venta", "estado": "propuesta", "motivo": None}, {"nombre": "registrar_fiado", "estado": "propuesta", "motivo": None}]
VEREDICTOS = [{"nombre": "registrar_venta", "estado": "aceptada", "motivo": None}, {"nombre": "registrar_fiado", "estado": "descartada", "motivo": "fuera_de_catalogo"}]
ORQUESTADOR = {**PASO, "agente": "orquestador", "modelo": "gemini-flash-lite", "ms": 640, "tokens": {"entrada": 812, "salida": 96}, "paso": 2, "herramientas": PROPUESTAS}
VALIDADOR = {**PASO, "agente": "validador", "modelo": None, "ms": 2, "tokens": None, "paso": 3, "herramientas": VEREDICTOS}
PERSISTENCIA = {**PASO, "agente": "persistencia", "modelo": None, "ms": 90, "tokens": None, "paso": 4, "herramientas": None}


def con(base, **cambios):
    return {**copy.deepcopy(base), **cambios}


@pytest.mark.parametrize("modelo,base", [
    (eventos.PayloadInicio, INICIO), (eventos.PayloadFin, FIN), (eventos.PayloadFin, con(FIN, estado="error")),
    (eventos.PayloadPaso, PASO), (eventos.PayloadPaso, ORQUESTADOR), (eventos.PayloadPaso, VALIDADOR), (eventos.PayloadPaso, PERSISTENCIA),
    (eventos.PayloadPaso, con(PERSISTENCIA, estado="omitido", ms=0)),
    (eventos.PayloadPaso, con(PASO, estado="en_curso", ms=0, tokens=None)),
    (eventos.PayloadPaso, con(ORQUESTADOR, estado="en_curso", ms=0, tokens=None, herramientas=None)),
    (eventos.PayloadPaso, con(ORQUESTADOR, estado="error", herramientas=None)),
    (eventos.PayloadPaso, con(VALIDADOR, estado="error", herramientas=None)),
])
def test_payloads_validos(modelo, base):
    assert modelo.model_validate(base).model_dump(mode="json") == base


@pytest.mark.parametrize("cambio", [
    {"agente": "percepcion"}, {"modelo": "m"}, {"paso": 1}, {"estado": "ok"}, {"ms": 1}, {"tokens": {"entrada": 0, "salida": 0}}, {"herramientas": []},
    {"tienda": "51900000001" * 3}, {"resumen": "x" * 301}, {"telefono": "51900000001"}, {"ts": -1},
])
def test_inicio_invalido(cambio):
    with pytest.raises(ValidationError):
        eventos.PayloadInicio.model_validate(con(INICIO, **cambio))


@pytest.mark.parametrize("cambio", [
    {"agente": "validador"}, {"modelo": "m"}, {"paso": 1}, {"estado": "en_curso"}, {"estado": "omitido"}, {"tokens": None},
    {"tokens": {"entrada": -1, "salida": 0}}, {"tokens": {"entrada": 1}}, {"herramientas": []}, {"ms": -1},
])
def test_fin_invalido(cambio):
    with pytest.raises(ValidationError):
        eventos.PayloadFin.model_validate(con(FIN, **cambio))


@pytest.mark.parametrize("base,cambio", [
    (PASO, {"paso": 0}), (PASO, {"agente": None}), (PASO, {"agente": "otro"}), (PASO, {"modelo": None}), (PASO, {"herramientas": PROPUESTAS}),
    (PASO, {"estado": "omitido"}), (PASO, {"estado": "en_curso"}), (PASO, {"estado": "en_curso", "ms": 0, "tokens": None, "herramientas": PROPUESTAS}),
    (ORQUESTADOR, {"estado": "en_curso", "ms": 5, "tokens": None, "herramientas": None}),
    (ORQUESTADOR, {"estado": "en_curso", "ms": 0, "tokens": {"entrada": 1, "salida": 1}, "herramientas": None}),
    (ORQUESTADOR, {"herramientas": None}), (ORQUESTADOR, {"herramientas": VEREDICTOS}), (ORQUESTADOR, {"modelo": None}),
    (VALIDADOR, {"modelo": "m"}), (VALIDADOR, {"tokens": {"entrada": 1, "salida": 1}}), (VALIDADOR, {"estado": "en_curso", "ms": 0, "herramientas": None}),
    (VALIDADOR, {"herramientas": None}), (VALIDADOR, {"herramientas": PROPUESTAS}), (VALIDADOR, {"estado": "omitido", "herramientas": None}),
    (PERSISTENCIA, {"modelo": "m"}), (PERSISTENCIA, {"tokens": {"entrada": 1, "salida": 1}}), (PERSISTENCIA, {"herramientas": VEREDICTOS}),
    (PERSISTENCIA, {"estado": "en_curso", "ms": 0}),
    (PASO, {"ms": -1}), (PASO, {"tokens": {"entrada": 1}}), (PASO, {"resumen": "x" * 301}),
])
def test_paso_invalido(base, cambio):
    with pytest.raises(ValidationError):
        eventos.PayloadPaso.model_validate(con(base, **cambio))


@pytest.mark.parametrize("herramienta", [
    {"nombre": "registrar_venta", "estado": "descartada", "motivo": None},
    {"nombre": "registrar_venta", "estado": "aceptada", "motivo": "fuera_de_catalogo"},
    {"nombre": "registrar_venta", "estado": "propuesta", "motivo": "fuera_de_catalogo"},
    {"nombre": "registrar_venta", "estado": "descartada", "motivo": "porque_si"},
    {"nombre": "hackear", "estado": "aceptada", "motivo": None},
    {"nombre": "registrar_venta", "estado": "aceptada", "motivo": None, "args": {"producto": "cafe"}},
    {"nombre": "registrar_venta", "estado": "talvez", "motivo": None},
])
def test_herramienta_invalida(herramienta):
    with pytest.raises(ValidationError):
        eventos.Herramienta.model_validate(herramienta)


def test_herramienta_desconocida_es_valida():
    assert eventos.Herramienta.model_validate({"nombre": "desconocida", "estado": "descartada", "motivo": "herramienta_desconocida"}).nombre == "desconocida"


def test_los_nombres_de_herramienta_coinciden_con_las_declaradas():
    declaradas = {f.name for f in agente.HERRAMIENTAS.function_declarations}
    assert set(eventos.NombreHerramienta.__args__) == declaradas | {"desconocida"}


def test_el_payload_no_expone_telefono_ni_argumentos():
    for modelo in (eventos.PayloadInicio, eventos.PayloadPaso, eventos.PayloadFin, eventos.Herramienta):
        assert not {"telefono", "numero", "args", "argumentos"} & set(modelo.model_fields)


@pytest.mark.parametrize("modelo,nombre,payload,ajeno", [
    (eventos.EjecucionInicio, "ejecucion.inicio", INICIO, FIN), (eventos.EjecucionPaso, "ejecucion.paso", PASO, INICIO), (eventos.EjecucionFin, "ejecucion.fin", FIN, INICIO),
])
def test_tramas_sse_llevan_id_monotonico_nombre_y_payload_de_su_tipo(modelo, nombre, payload, ajeno):
    e = modelo.model_validate({"id": 7, "event": nombre, "data": payload})
    assert e.id == 7 and e.event == nombre
    for invalida in ({"id": 7, "event": "otro", "data": payload}, {"id": -1, "event": nombre, "data": payload}, {"id": 7, "event": nombre, "data": ajeno}):
        with pytest.raises(ValidationError):
            modelo.model_validate(invalida)


def test_secuencia_de_ejemplo_con_audio_es_valida_y_los_pasos_se_correlacionan_por_indice():
    secuencia = [
        ("ejecucion.inicio", INICIO),
        ("ejecucion.paso", con(PASO, estado="en_curso", ms=0, tokens=None)),
        ("ejecucion.paso", PASO),
        ("ejecucion.paso", con(ORQUESTADOR, estado="en_curso", ms=0, tokens=None, herramientas=None)),
        ("ejecucion.paso", ORQUESTADOR),
        ("ejecucion.paso", VALIDADOR),
        ("ejecucion.paso", PERSISTENCIA),
        ("ejecucion.fin", FIN),
    ]
    adaptador = eventos.adaptador_evento()
    eventos_validos = [adaptador.validate_python({"id": i + 1, "event": nombre, "data": data}) for i, (nombre, data) in enumerate(secuencia)]
    assert [e.id for e in eventos_validos] == list(range(1, 9))
    orq, val = eventos_validos[4].data.herramientas, eventos_validos[5].data.herramientas
    assert [h.nombre for h in orq] == [h.nombre for h in val]
