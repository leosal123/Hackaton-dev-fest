from __future__ import annotations

from pydantic import BaseModel

from app.modules.agentes.domain.contratos import MensajeRespuesta  # noqa: F401
from app.modules.panel.domain.contratos import PanelRespuesta, TiendasRespuesta  # noqa: F401


class SaludRespuesta(BaseModel):
    ok: bool
    gemini: bool
    modelo: str
