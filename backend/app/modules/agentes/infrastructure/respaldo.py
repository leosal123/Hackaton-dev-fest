from __future__ import annotations

import asyncio
import logging
from typing import Any, override

from google.adk.models import FallbackModel
from google.adk.models._fallback_model import _RequestSnapshot
from google.adk.models.base_llm import BaseLlm
from pydantic import PrivateAttr

from app import config
from app.shared.modelos import DEEPSEEK, OPENCODE_URL, PRIMARIO, SESION_OPENCODE, TOPE_S, respuesta_vacia, sin_respuesta

log = logging.getLogger("gemmype.respaldo")


class ModeloConTope(BaseLlm):
    destino: Any
    tope_s: float = TOPE_S

    @property
    @override
    def capabilities(self):
        return self.destino.capabilities

    @override
    async def generate_content_async(self, llm_request, stream: bool = False):
        async with asyncio.timeout(self.tope_s):
            async for respuesta in self.destino.generate_content_async(llm_request, stream):
                yield respuesta


class CadenaGemini(FallbackModel):
    tope_s: float = TOPE_S
    etiquetas: list[str] = []
    _topes: dict[int, ModeloConTope] = PrivateAttr(default_factory=dict)

    @override
    def _should_fall_back(self, error: BaseException) -> bool:
        return sin_respuesta(error)

    @override
    def _delegate(self, entry: str | BaseLlm) -> BaseLlm:
        base = super()._delegate(entry)
        envoltura = self._topes.get(id(base))
        if envoltura is None:
            envoltura = ModeloConTope(model=base.model, destino=base, tope_s=self.tope_s)
            self._topes[id(base)] = envoltura
        return envoltura

    def _etiqueta(self, index: int, delegate: BaseLlm) -> str:
        if index < len(self.etiquetas):
            return self.etiquetas[index]
        return delegate.model

    @override
    async def generate_content_async(self, llm_request, stream: bool = False):
        ultimo = len(self.models) - 1
        for index, entry in enumerate(self.models):
            delegate = self._delegate(entry)
            etiqueta = self._etiqueta(index, delegate)
            copia = _RequestSnapshot.of(llm_request) if index < ultimo else None
            llm_request.model = delegate.model
            emitidas = []
            try:
                async for respuesta in delegate.generate_content_async(llm_request, stream):
                    if not respuesta.model_version and llm_request.model:
                        respuesta = respuesta.model_copy(update={"model_version": llm_request.model})
                    if stream:
                        yield respuesta
                    else:
                        emitidas.append(respuesta)
                if stream:
                    return
                if any(not respuesta_vacia(respuesta) for respuesta in emitidas) or index == ultimo:
                    for respuesta in emitidas:
                        yield respuesta
                    return
                log.warning("%s contestó vacío", etiqueta)
            except Exception as exc:
                if index == ultimo or not sin_respuesta(exc):
                    raise
                log.warning("%s no contestó (%s)", etiqueta, type(exc).__name__)
            if copia is not None:
                copia.restore(llm_request)


def cliente_gemini(clave: str | None = None) -> dict[str, Any]:
    ajustes = config.ajustes()
    if ajustes.google_genai_use_vertexai:
        return {
            "vertexai": True,
            "project": ajustes.google_cloud_project.strip(),
            "location": ajustes.google_cloud_location.strip() or "global",
        }
    if clave is None:
        clave = ajustes.gemini_api_key.get_secret_value().strip()
    return {"vertexai": False, "api_key": clave}


def _deepseek() -> Any | None:
    clave = config.ajustes().opencode_go.get_secret_value().strip()
    if not clave:
        return None
    from google.adk.integrations.openai._openai_llm import OpenAILlm
    from openai import AsyncOpenAI

    return OpenAILlm(
        model=DEEPSEEK,
        client=AsyncOpenAI(
            api_key=clave,
            base_url=OPENCODE_URL,
            default_headers={"User-Agent": "gemmype/1.0", "x-opencode-session": SESION_OPENCODE},
        ),
    )


def cadena_gemini() -> CadenaGemini:
    from google.adk.models.google_llm import Gemini

    ajustes = config.ajustes()
    modelos: list[Any] = []
    etiquetas: list[str] = []
    if ajustes.google_genai_use_vertexai:
        modelos.append(Gemini(model=PRIMARIO, client_kwargs=cliente_gemini()))
        etiquetas.append("Vertex")
    for nombre, clave in config.proveedores(ajustes):
        if nombre == "OPENCODE_GO":
            respaldo = _deepseek()
            if respaldo is None:
                continue
            modelos.append(respaldo)
        else:
            modelos.append(Gemini(model=PRIMARIO, client_kwargs=cliente_gemini(clave)))
        etiquetas.append(nombre)
    if not modelos:
        raise ValueError("Configura GEMINI_API_KEY de Google AI Studio.")
    return CadenaGemini(models=modelos, etiquetas=etiquetas)
