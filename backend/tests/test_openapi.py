import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import CABECERA_ADMIN, NUMERO
from pydantic import TypeAdapter

import seed_demo
from app import main
from app.modules.agentes import application as agentes
from app.modules.panel.domain import contratos as contratos_panel
from scripts import exportar_openapi

contratos = SimpleNamespace(
    SaludRespuesta=main.SaludRespuesta, MensajeRespuesta=agentes.MensajeRespuesta,
    PanelRespuesta=contratos_panel.PanelRespuesta, TiendasRespuesta=contratos_panel.TiendasRespuesta,
)
RUTA = Path(__file__).resolve().parent.parent / "openapi.json"


def test_openapi_json_esta_actualizado():
    assert RUTA.read_text(encoding="utf-8") == exportar_openapi.generar(), "openapi.json desactualizado: uv run --project backend python backend/scripts/exportar_openapi.py"


def test_la_generacion_es_determinista():
    assert exportar_openapi.generar() == exportar_openapi.generar()


def test_rutas_documentadas_con_modelos_de_respuesta():
    rutas = main.app.openapi()["paths"]
    for ruta, metodo in [("/api/salud", "get"), ("/api/mensaje", "post"), ("/api/panel", "get"), ("/api/tiendas", "get"), ("/api/panel/comandos", "post")]:
        ok = rutas[ruta][metodo]["responses"]["200"]["content"]["application/json"]["schema"]
        assert ok, ruta
    assert {"401", "404", "409", "422", "429"} <= set(rutas["/api/panel/comandos"]["post"]["responses"])


def test_comando_documentado_como_union_discriminada_por_tipo():
    esquema = main.app.openapi()["components"]["schemas"]
    cuerpo = main.app.openapi()["paths"]["/api/panel/comandos"]["post"]["requestBody"]["content"]["application/json"]["schema"]
    assert cuerpo["discriminator"]["propertyName"] == "tipo"
    assert set(cuerpo["discriminator"]["mapping"]) == {"ajustar_stock", "registrar_abono"}
    assert esquema["ComandoAjustarStock"]["required"] == ["tipo", "datos", "idempotency_key"]


def test_panel_discrimina_la_respuesta_por_vacio():
    esquema = main.app.openapi()["paths"]["/api/panel"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
    assert esquema["discriminator"]["propertyName"] == "vacio" and set(esquema["discriminator"]["mapping"]) == {"true", "false"}


def test_eventos_sse_publican_componentes_y_endpoint():
    esquema = main.app.openapi()
    for nombre in ("PayloadInicio", "PayloadPaso", "PayloadFin", "Herramienta", "EjecucionInicio", "EjecucionPaso", "EjecucionFin", "TokensEjecucion"):
        assert nombre in esquema["components"]["schemas"], nombre
    endpoint = esquema["paths"]["/api/panel/eventos"]["get"]
    contenido = endpoint["responses"]["200"]["content"]
    assert "text/event-stream" in contenido
    assert contenido["text/event-stream"]["schema"]["type"] == "string"
    assert {"401", "404", "429"} <= set(endpoint["responses"])
    cabeceras = {
        p["name"].lower()
        for p in endpoint["parameters"]
        if p["in"] == "header"
    }
    assert {"x-panel-token", "x-panel-clave", "last-event-id"} <= cabeceras


def test_el_esquema_no_contiene_referencias_rotas():
    esquema = main.app.openapi()
    nombres = set(esquema["components"]["schemas"])
    destinos = {t.split('"', 1)[0].rsplit("/", 1)[-1] for t in json.dumps(esquema).split('"$ref": "')[1:]}
    assert destinos <= nombres, destinos - nombres


def forma(modelo, cuerpo):
    adaptador = TypeAdapter(modelo)
    return adaptador.dump_python(adaptador.validate_python(cuerpo), mode="json", exclude_unset=True)


def test_salud_refleja_el_json_actual(cliente_app):
    cuerpo = cliente_app.get("/api/salud").json()
    assert set(cuerpo) == {"ok", "gemini", "modelo"} and forma(contratos.SaludRespuesta, cuerpo) == cuerpo


@pytest.fixture
def tienda_rica(tienda_lista):
    def ampliar(est):
        negocio_ops = [
            {"tipo": "venta", "producto": "cafe", "cantidad": 2}, {"tipo": "gasto", "concepto": "Luz", "monto": 30.0},
            {"tipo": "abono", "cliente": "Carlos", "monto": 5.0}, {"tipo": "ingreso", "concepto": "Extra", "monto": 3.0},
            {"tipo": "compra", "proveedor": "Prov", "items": [{"producto": "cafe", "cantidad": 3, "costo_unit": 1.5}], "total": 4.5},
            {"tipo": "ajuste", "producto": "cafe", "cantidad": 40},
        ]
        seed_demo.negocio.aplicar_ops(est, negocio_ops, "boleta")

    seed_demo.negocio.transaccion(NUMERO, ampliar)
    seed_demo.negocio.transaccion("demo-bodega", lambda e: seed_demo.armar(e, "bodega", "Bodega", seed_demo.TIENDAS[0][3]))
    return tienda_lista


def test_panel_refleja_el_json_actual(cliente_app, tienda_rica, cabecera_dueno):
    for cabecera in (cabecera_dueno, CABECERA_ADMIN):
        cuerpo = cliente_app.get("/api/panel", headers=cabecera).json()
        assert forma(contratos.PanelRespuesta, cuerpo) == cuerpo
    assert cuerpo["vacio"] is False and cuerpo["movimientos"] and cuerpo["chat"] and cuerpo["traza"] and cuerpo["alertas"] is not None


def test_panel_vacio_refleja_el_json_actual(cliente_app):
    cuerpo = cliente_app.get("/api/panel", headers=CABECERA_ADMIN).json()
    assert cuerpo == {"vacio": True} and forma(contratos.PanelRespuesta, cuerpo) == cuerpo


def test_tiendas_refleja_el_json_actual(cliente_app, tienda_rica):
    cuerpo = cliente_app.get("/api/tiendas", headers=CABECERA_ADMIN).json()
    assert len(cuerpo["tiendas"]) == 2 and forma(contratos.TiendasRespuesta, cuerpo) == cuerpo


def test_mensaje_refleja_el_json_actual(cliente_app, monkeypatch):
    respuesta = {
        "respuesta": "Listo", "intencion": "venta", "transcripcion": "vendí", "modelo": "m", "ms": 12, "descartadas": ["x"],
        "operaciones": [{"tipo": "venta", "producto": "cafe", "cantidad": 1}],
        "llamadas": [{"nombre": "registrar_venta", "args": {"producto": "cafe", "cantidad": 1}}],
        "confirmacion": {"pregunta": "¿Cuál?", "accion": {"tipo": "venta", "cantidad": 1, "cliente": None}, "opciones": [{"etiqueta": "Café", "producto": "cafe"}]},
        "boleta": {"comercio": "C", "total": 10.0, "resumen": "r", "sugerencia": "gasto", "items": [{"producto": "cafe", "cantidad": 1, "costo_unit": 2.0}, {"producto": "te", "cantidad": 2}]},
    }

    async def falso(**_):
        return respuesta

    monkeypatch.setattr(main, "consultar_gemini", falso)
    monkeypatch.setenv("ENABLE_DEMO_API", "1")
    cuerpo = cliente_app.post("/api/mensaje", data={"texto": "vendí", "contexto": "{}"}).json()
    assert cuerpo == respuesta and forma(contratos.MensajeRespuesta, cuerpo) == cuerpo
    vacia = {**respuesta, "confirmacion": None, "boleta": None}
    assert forma(contratos.MensajeRespuesta, vacia) == vacia
