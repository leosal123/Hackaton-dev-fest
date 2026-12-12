from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from pydantic import SecretStr
from pydantic_settings import BaseSettings

load_dotenv()

RUTA_ESTADO_POR_DEFECTO = Path(__file__).resolve().parent.parent / "data" / "estado.json"


class Ajustes(BaseSettings):
    gemmype_data: Path = RUTA_ESTADO_POR_DEFECTO
    gemmype_store: str = "archivo"
    tz_offset_horas: str = "-5"
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173"
    enable_demo_api: str = "0"
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_model_percepcion: str = "gemini-3.5-flash"
    gemini_model_orquestador: str = ""
    google_genai_use_vertexai: bool = False
    google_cloud_project: str = ""
    google_cloud_location: str = ""
    gemmype_cola: str = "inline"
    cloud_tasks_location: str = "southamerica-east1"
    cloud_tasks_queue: str = "gemmype-webhooks"
    cloud_tasks_service_url: str = ""
    cloud_tasks_service_account: str = ""
    k_service: str = ""
    whatsapp_api_version: str = "v22.0"
    whatsapp_verify_token: SecretStr = SecretStr("")
    whatsapp_access_token: SecretStr = SecretStr("")
    whatsapp_phone_number_id: str = ""
    whatsapp_allowed_numbers: str = ""
    meta_app_secret: SecretStr = SecretStr("")
    public_url: str = ""
    registro_abierto: str = ""
    max_tiendas: str = "50"
    cuota_dia: str = "150"
    panel_clave: SecretStr = SecretStr("")
    panel_secreto: SecretStr = SecretStr("")
    panel_numero: str = ""


def ajustes() -> Ajustes:
    return Ajustes()
