from __future__ import annotations

from pathlib import Path
from urllib.parse import SplitResult, urlsplit

from dotenv import load_dotenv
from pydantic import SecretStr
from pydantic_settings import BaseSettings

load_dotenv()

RUTA_ESTADO_POR_DEFECTO = Path(__file__).resolve().parent.parent / "data" / "estado.json"


class Ajustes(BaseSettings):
    gemmype_data: Path = RUTA_ESTADO_POR_DEFECTO
    gemmype_store: str = "archivo"
    tz_offset_horas: str = "-5"
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173,http://127.0.0.1:5173"
    enable_demo_api: str = "0"
    gemini_api_key: SecretStr = SecretStr("")
    gemini_api_key_1: SecretStr = SecretStr("")
    gemini_api_key_2: SecretStr = SecretStr("")
    opencode_go: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.8-flash"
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
    panel_public_url: str = ""
    registro_abierto: str = ""
    max_tiendas: str = "50"
    cuota_dia: str = "150"
    panel_clave: SecretStr = SecretStr("")
    panel_secreto: SecretStr = SecretStr("")
    panel_numero: str = ""
    mcp_allowed_hosts: str = "localhost:*,127.0.0.1:*"
    mcp_allowed_origins: str = "http://localhost:*,http://127.0.0.1:*"


def ajustes() -> Ajustes:
    return Ajustes()


def proveedores(ajustes: Ajustes) -> list[tuple[str, str]]:
    if ajustes.google_genai_use_vertexai:
        clave = ajustes.opencode_go.get_secret_value().strip()
        return [("OPENCODE_GO", clave)] if clave else []
    candidatos = (
        ("GEMINI_API_KEY_2", ajustes.gemini_api_key_2.get_secret_value().strip()),
        ("OPENCODE_GO", ajustes.opencode_go.get_secret_value().strip()),
        (
            "GEMINI_API_KEY",
            ajustes.gemini_api_key.get_secret_value().strip() or ajustes.gemini_api_key_1.get_secret_value().strip(),
        ),
    )
    resultado: list[tuple[str, str]] = []
    vistas_gemini: set[str] = set()
    for nombre, valor in candidatos:
        if not valor:
            continue
        if nombre != "OPENCODE_GO":
            if valor in vistas_gemini:
                continue
            vistas_gemini.add(valor)
        resultado.append((nombre, valor))
    return resultado


def _url_http(valor: str) -> SplitResult | None:
    """Valida una URL HTTP sin credenciales, query ni fragmento."""
    if not valor or any(c.isspace() for c in valor):
        return None
    if any(c in valor for c in ("*", "?", "#", "\\")):
        return None

    try:
        url = urlsplit(valor)
        puerto = url.port
    except ValueError:
        return None

    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or puerto == 0
    ):
        return None

    return url


def origenes_cors(valor: str) -> list[str]:
    """Allowlist explicita de origenes del navegador."""
    resultado = []

    for entrada in valor.split(","):
        entrada = entrada.strip()

        if not entrada:
            continue

        url = _url_http(entrada)

        if url is None or url.path not in ("", "/"):
            raise ValueError(
                "CORS_ORIGINS debe contener origenes HTTP(S) "
                "sin comodines, rutas ni credenciales"
            )

        origen = f"{url.scheme}://{url.netloc}"

        if origen not in resultado:
            resultado.append(origen)

    return resultado


def url_panel_publica(valor: str) -> str | None:
    """URL HTTPS del frontend al que se envia el enlace personal."""
    valor = valor.strip()
    url = _url_http(valor)

    if url is None or url.scheme != "https":
        return None

    return valor
