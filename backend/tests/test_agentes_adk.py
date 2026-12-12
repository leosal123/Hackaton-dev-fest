from __future__ import annotations

import asyncio
from typing import Any

import pytest
from conftest import Conversacion
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from google.adk.events import Event
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.modules.acceso import application as acceso
from app.modules.agentes import application as agentes
from app.modules.agentes.infrastructure.pipeline import Validador, definiciones
from app.modules.negocio import application as negocio
from app.modules.trazas import application as trazas
from app.modules.whatsapp import application as whatsapp

TIENDA = "aabbccddeeff"
CATALOGO = {"cafe": {"nombre": "Cafe", "precio": 5, "stock": 10}}


class ModeloFalso(BaseLlm):
    respuestas: list[types.Content]
    solicitudes: list[Any] = []

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"falso-.*"]

    async def generate_content_async(self, llm_request, stream=False):
        self.solicitudes.append(llm_request)
        if not self.respuestas:
            raise AssertionError("Llamada al modelo no prevista")
        yield LlmResponse(content=self.respuestas.pop(0),
                          usage_metadata=types.GenerateContentResponseUsageMetadata(prompt_token_count=12, candidates_token_count=3))


def texto(valor: str) -> types.Content:
    return types.Content(role="model", parts=[types.Part(text=valor)])


def orquestador(producto: str = "cafe") -> ModeloFalso:
    llamadas = types.Content(role="model", parts=[
        types.Part(function_call=types.FunctionCall(name="registrar_venta", args={"producto": producto, "cantidad": 2})),
        types.Part(function_call=types.FunctionCall(name="responder", args={"mensaje": "Listo", "intencion": "venta", "transcripcion": ""})),
    ])
    return ModeloFalso(model="falso-orquestador", respuestas=[llamadas, texto("Listo")])


def ejecutar(percepcion, orquestacion, media=None):
    async def flujo():
        seguimiento = agentes.Seguimiento(TIENDA)
        try:
            resultado = await agentes.consultar_gemini("vendi dos cafes", CATALOGO, {}, media, seguimiento=seguimiento,
                                                       modelos={"percepcion": percepcion, "orquestador": orquestacion})
        except Exception:
            await seguimiento.finalizar("error")
            raise
        await seguimiento.finalizar("ok")
        return resultado

    return asyncio.run(flujo())


def test_registro_de_agentes():
    registro = definiciones("modelo-flash", "modelo-lite")
    assert [a.nombre for a in registro] == ["percepcion", "orquestador", "validador"]
    assert all(a.instrucciones for a in registro)
    assert registro[0].modelo and registro[1].modelo and registro[2].modelo is None
    assert set(registro[1].herramientas) == {d.name for d in agentes.HERRAMIENTAS.function_declarations}
    assert not registro[0].herramientas and not registro[2].herramientas


def test_texto_omite_percepcion_y_valida_venta():
    percepcion = ModeloFalso(model="falso-percepcion", respuestas=[])
    resultado = ejecutar(percepcion, orquestador())
    assert resultado["operaciones"] == [{"tipo": "venta", "producto": "cafe", "cantidad": 2}]
    assert not percepcion.solicitudes
    eventos = trazas.leer_eventos(TIENDA, 0, 50)
    assert eventos[0].event == "ejecucion.inicio" and eventos[-1].event == "ejecucion.fin"
    assert all(e.data.agente != "percepcion" for e in eventos)
    val = next(e.data for e in eventos if e.data.agente == "validador")
    assert val.herramientas[0].estado == "aceptada"
    assert eventos[-1].data.tokens.entrada >= 12


@pytest.mark.parametrize("mime", ["image/jpeg", "audio/ogg"])
def test_media_se_procesa_antes_de_orquestar(mime):
    percepcion = ModeloFalso(model="falso-percepcion", respuestas=[texto("Dos cafes")])
    modelo = orquestador()
    resultado = ejecutar(percepcion, modelo, (b"fake-media", mime))
    assert resultado["transcripcion"] == "Dos cafes"
    assert len(percepcion.solicitudes) == 1
    assert all(p.inline_data is None for r in modelo.solicitudes for c in r.contents for p in c.parts or [])
    pasos = [e.data.agente for e in trazas.leer_eventos(TIENDA, 0, 50) if e.event == "ejecucion.paso"]
    assert pasos.index("percepcion") < pasos.index("orquestador") < pasos.index("validador")


def test_foto_de_compra_directa_pasa_a_confirmacion():
    percepcion = ModeloFalso(model="falso-percepcion", respuestas=[texto("Boleta de dos cafés")])
    propuesta = types.Content(role="model", parts=[
        types.Part(function_call=types.FunctionCall(name="registrar_compra", args={
            "total": 100, "items": [{"producto": "cafe", "cantidad": 2, "costo_unitario": 2}],
        })),
        types.Part(function_call=types.FunctionCall(name="responder", args={"mensaje": "Listo", "intencion": "compra"})),
    ])
    modelo = ModeloFalso(model="falso-orquestador", respuestas=[propuesta, texto("Listo")])
    resultado = ejecutar(percepcion, modelo, (b"foto-simulada", "image/jpeg"))
    assert resultado["operaciones"] == []
    assert resultado["boleta"]["sugerencia"] == "compra"
    assert resultado["boleta"]["total"] == 100


def test_catalogo_invalido_no_genera_operacion():
    resultado = ejecutar(ModeloFalso(model="falso-percepcion", respuestas=[]), orquestador("no_existe"))
    assert resultado["operaciones"] == [] and resultado["descartadas"]
    val = next(e.data for e in trazas.leer_eventos(TIENDA, 0, 50) if e.data.agente == "validador")
    assert val.herramientas[0].estado == "descartada"


def test_no_se_puede_saltar_validador(monkeypatch):
    async def sin_validacion(self, ctx):
        yield Event(author=self.name, invocation_id=ctx.invocation_id)

    monkeypatch.setattr(Validador, "_run_async_impl", sin_validacion)
    with pytest.raises(HTTPException) as error:
        ejecutar(ModeloFalso(model="falso-percepcion", respuestas=[]), orquestador())
    assert error.value.status_code == 502
    assert trazas.leer_eventos(TIENDA, 0, 50)[-1].data.estado == "error"


@pytest.mark.parametrize("producto,delta,estado", [("cafe", 2, "ok"), ("no_existe", 0, "omitido")])
def test_webhook_persiste_solo_operaciones_validadas(tienda_lista, enviados, producto, delta, estado):
    async def consultar(**kwargs):
        return await agentes.consultar_gemini(**kwargs, modelos={"orquestador": orquestador(producto)})

    stock = negocio.snapshot(tienda_lista)["inventario"]["cafe"]["stock"]
    app = FastAPI()
    app.include_router(whatsapp.crear_router(consultar))
    Conversacion(TestClient(app), tienda_lista).texto("vendi dos cafes")
    assert negocio.snapshot(tienda_lista)["inventario"]["cafe"]["stock"] == stock - delta
    eventos = trazas.leer_eventos(acceso.id_publico(tienda_lista), 0, 50)
    assert eventos[-1].data.estado == "ok"
    persistencia = next(e.data for e in eventos if e.data.agente == "persistencia")
    assert persistencia.estado == estado


def test_vertex_no_requiere_api_key(monkeypatch):
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "proyecto-prueba")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "global")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert agentes.gemini_disponible()
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "")
    assert not agentes.gemini_disponible()
