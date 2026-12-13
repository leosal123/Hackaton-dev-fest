from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from google import genai
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from google.genai.errors import ClientError, ServerError

from app.modules.agentes import application as agentes
from app.modules.agentes.infrastructure.pipeline import crear_pipeline
from app.modules.agentes.infrastructure.respaldo import CadenaGemini, cliente_gemini
from app.modules.agentes.infrastructure.telemetria import Seguimiento
from app.modules.mcp.constructor import desde_gemini
from app.shared.modelos import DEEPSEEK, PRIMARIO, sin_respuesta


class _Modelo(BaseLlm):
    llamadas: list[str] = []
    error: Exception | None = None
    espera: float = 0
    vacio: bool = False

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r".*"]

    async def generate_content_async(self, llm_request, stream=False):
        self.llamadas.append(str(llm_request.model))
        if self.espera:
            await asyncio.sleep(self.espera)
        if self.error is not None:
            raise self.error
        texto = "" if self.vacio else "ok"
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=texto)]))


def _error(codigo: int):
    cuerpo = {"error": {"message": "fallo", "status": "ERROR"}}
    if codigo >= 500:
        return ServerError(codigo, cuerpo)
    return ClientError(codigo, cuerpo)


def _pedido() -> LlmRequest:
    return LlmRequest(contents=[types.Content(role="user", parts=[types.Part(text="hola")])])


async def _primera(cadena: CadenaGemini) -> LlmResponse:
    async for respuesta in cadena.generate_content_async(_pedido()):
        return respuesta
    raise AssertionError("sin respuesta")


def test_el_modelo_de_las_dos_claves_es_gemini_38():
    assert PRIMARIO == "gemini-3.8-flash"


@pytest.mark.parametrize("codigo", [400, 401, 402, 403, 404, 408, 429, 500, 502, 503, 504])
def test_un_corte_del_proveedor_cuenta_como_silencio(codigo):
    assert sin_respuesta(_error(codigo))


def test_un_error_de_programa_no_es_silencio():
    assert not sin_respuesta(ValueError("spec inválida"))


def test_si_la_primera_clave_no_contesta_responde_la_segunda():
    primera = _Modelo(model=PRIMARIO, error=_error(503))
    segunda = _Modelo(model=PRIMARIO)
    ultimo = _Modelo(model=DEEPSEEK)
    cadena = CadenaGemini(models=[primera, segunda, ultimo])

    respuesta = asyncio.run(_primera(cadena))

    assert respuesta.model_version == PRIMARIO
    assert segunda.llamadas == [PRIMARIO]
    assert ultimo.llamadas == []


def test_si_las_dos_claves_callan_responde_opencode():
    cadena = CadenaGemini(models=[
        _Modelo(model=PRIMARIO, error=_error(503)),
        _Modelo(model=PRIMARIO, error=TimeoutError()),
        _Modelo(model=DEEPSEEK),
    ])

    respuesta = asyncio.run(_primera(cadena))

    assert respuesta.model_version == DEEPSEEK


@pytest.mark.parametrize("codigo", [400, 402])
def test_un_rechazo_del_proveedor_pasa_al_siguiente(codigo):
    segunda = _Modelo(model=DEEPSEEK)
    cadena = CadenaGemini(models=[_Modelo(model=PRIMARIO, error=_error(codigo)), segunda])

    respuesta = asyncio.run(_primera(cadena))

    assert respuesta.model_version == DEEPSEEK
    assert segunda.llamadas == [DEEPSEEK]


def test_una_respuesta_vacia_pasa_al_siguiente():
    segunda = _Modelo(model=DEEPSEEK)
    cadena = CadenaGemini(models=[_Modelo(model=PRIMARIO, vacio=True), segunda])

    respuesta = asyncio.run(_primera(cadena))

    assert respuesta.model_version == DEEPSEEK
    assert segunda.llamadas == [DEEPSEEK]


def test_una_clave_que_no_termina_pasa_a_la_siguiente():
    lenta = _Modelo(model=PRIMARIO, espera=5)
    segunda = _Modelo(model=PRIMARIO)
    cadena = CadenaGemini(models=[lenta, segunda], tope_s=0.05)

    respuesta = asyncio.run(_primera(cadena))

    assert respuesta.model_version == PRIMARIO
    assert segunda.llamadas == [PRIMARIO]


def test_el_pipeline_real_usa_la_cadena_y_un_doble_de_prueba_la_reemplaza(monkeypatch):
    monkeypatch.delenv("OPENCODE_GO", raising=False)
    seguimiento = Seguimiento()
    pipeline = crear_pipeline("ignorado", "ignorado", True, seguimiento)
    cadenas = [getattr(agente, "model", None) for agente in pipeline.sub_agents]
    nombres = [[entrada if isinstance(entrada, str) else entrada.model for entrada in modelo.models] for modelo in cadenas if isinstance(modelo, CadenaGemini)]
    assert nombres == [[PRIMARIO], [PRIMARIO]]

    falso = _Modelo(model="falso")
    con_doble = crear_pipeline("ignorado", "ignorado", False, seguimiento, {"orquestador": falso})
    assert con_doble.sub_agents[0].model is falso


def test_la_respuesta_nombra_el_modelo_que_contesto():
    from tests.test_agentes_adk import ejecutar, orquestador

    segunda = orquestador()
    segunda.model = PRIMARIO
    cadena = CadenaGemini(models=[_Modelo(model=PRIMARIO, error=_error(503)), segunda])

    resultado = ejecutar(_Modelo(model="falso-percepcion"), cadena)

    assert resultado["modelo"] == PRIMARIO


def test_un_error_de_programa_no_cambia_de_proveedor():
    siguiente = _Modelo(model=DEEPSEEK)
    cadena = CadenaGemini(models=[_Modelo(model=PRIMARIO, error=ValueError("bug")), siguiente])

    with pytest.raises(ValueError):
        asyncio.run(_primera(cadena))

    assert siguiente.llamadas == []


def test_la_cadena_empieza_en_la_clave_2_sigue_con_opencode_y_cierra_en_la_clave_1(monkeypatch):
    monkeypatch.setenv("OPENCODE_GO", "clave-opencode")
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "clave-2")
    pipeline = crear_pipeline("ignorado", "ignorado", False, Seguimiento())
    modelos = pipeline.sub_agents[0].model.models
    assert [modelo.model for modelo in modelos] == [PRIMARIO, DEEPSEEK, PRIMARIO]
    assert [modelo.client_kwargs["api_key"] for modelo in (modelos[0], modelos[2])] == ["clave-2", "clave-1"]
    assert "opencode.ai/inference/go/openai/v1" in str(modelos[1].client.base_url)


def test_sin_la_primera_clave_empieza_por_la_segunda(monkeypatch):
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY_2", "clave-2")
    pipeline = crear_pipeline("ignorado", "ignorado", False, Seguimiento())
    modelos = pipeline.sub_agents[0].model.models
    assert [modelo.client_kwargs["api_key"] for modelo in modelos] == ["clave-2"]
    assert agentes.gemini_disponible()


def _clientes(generar_de):
    def fabricar(**kwargs):
        generar = generar_de(kwargs.get("api_key"))

        class ClienteAsync:
            models = SimpleNamespace(generate_content=generar)

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        return SimpleNamespace(aio=ClienteAsync())

    return Mock(side_effect=fabricar)


def test_el_constructor_usa_la_primera_clave(monkeypatch):
    llamadas: list[str] = []

    def generar(clave):
        async def llamar(*args, **kwargs):
            llamadas.append(clave)
            assert kwargs["model"] == PRIMARIO
            return SimpleNamespace(text=json.dumps({"nombre": "stock"}))

        return llamar

    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "clave-2")
    monkeypatch.setattr(genai, "Client", _clientes(generar))

    assert asyncio.run(desde_gemini("stock bajo")) == {"nombre": "stock"}
    assert llamadas == ["clave-2"]


def test_el_constructor_pasa_a_la_segunda_clave(monkeypatch):
    llamadas: list[str] = []

    def generar(clave):
        async def llamar(*args, **kwargs):
            llamadas.append(clave)
            if clave == "clave-2":
                raise ServerError(503, {"error": {"message": "no", "status": "UNAVAILABLE"}})
            return SimpleNamespace(text=json.dumps({"nombre": "stock"}))

        return llamar

    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "clave-2")
    monkeypatch.setattr(genai, "Client", _clientes(generar))

    assert asyncio.run(desde_gemini("stock bajo")) == {"nombre": "stock"}
    assert llamadas == ["clave-2", "clave-1"]


def test_el_constructor_usa_deepseek_si_las_dos_claves_callan(monkeypatch):
    llamadas: list[str] = []

    def generar(clave):
        async def llamar(*args, **kwargs):
            llamadas.append(clave)
            raise ServerError(503, {"error": {"message": "no", "status": "UNAVAILABLE"}})

        return llamar

    class Respuesta:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": json.dumps({"nombre": "stock"})}}]}

    class Http:
        def __init__(self, timeout):
            self.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers, json):
            llamadas.append(json["model"])
            assert headers["x-opencode-session"]
            assert "opencode.ai/inference/go" in url
            return Respuesta()

    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "clave-2")
    monkeypatch.setenv("OPENCODE_GO", "clave-opencode")
    monkeypatch.setattr(genai, "Client", _clientes(generar))
    monkeypatch.setattr("app.modules.mcp.constructor.httpx.AsyncClient", Http)

    assert asyncio.run(desde_gemini("stock bajo")) == {"nombre": "stock"}
    assert llamadas == ["clave-2", DEEPSEEK]


def test_el_seguimiento_sustituye_el_modelo_anunciado_por_el_que_contesto():
    async def flujo():
        seguimiento = Seguimiento()
        await seguimiento.antes_modelo("orquestador", PRIMARIO)
        seguimiento.despues_modelo("orquestador", None, DEEPSEEK)
        assert seguimiento.modelo_efectivo == DEEPSEEK
        assert seguimiento.activos["orquestador"].modelo == DEEPSEEK

    asyncio.run(flujo())


def test_ai_studio_no_pide_ubicacion_ni_modelos_separados(monkeypatch):
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "southamerica-east1")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "gdp-event-y37umq")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-studio")
    monkeypatch.delenv("GEMINI_MODEL_PERCEPCION", raising=False)
    monkeypatch.delenv("GEMINI_MODEL_ORQUESTADOR", raising=False)

    opciones = cliente_gemini()

    assert opciones == {"vertexai": False, "api_key": "clave-studio"}


def test_salud_anuncia_el_modelo_primario(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_MODEL_ORQUESTADOR", raising=False)
    assert agentes.MODELO == PRIMARIO
