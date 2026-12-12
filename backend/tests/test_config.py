from app import config


def test_los_valores_por_defecto_son_los_de_siempre(monkeypatch):
    for nombre in (
        "GEMMYPE_DATA", "GEMMYPE_STORE", "TZ_OFFSET_HORAS", "CORS_ORIGINS", "ENABLE_DEMO_API", "GEMINI_MODEL",
        "WHATSAPP_API_VERSION", "MAX_TIENDAS", "CUOTA_DIA", "REGISTRO_ABIERTO", "PANEL_CLAVE",
    ):
        monkeypatch.delenv(nombre, raising=False)
    a = config.ajustes()
    assert a.gemmype_data.parts[-2:] == ("data", "estado.json") and a.gemmype_data.parent.parent.name == "backend"
    assert (a.gemmype_store, a.tz_offset_horas, a.enable_demo_api, a.gemini_model, a.whatsapp_api_version) == ("archivo", "-5", "0", "gemini-3.5-flash-lite", "v22.0")
    assert (a.max_tiendas, a.cuota_dia, a.registro_abierto, a.panel_clave.get_secret_value()) == ("50", "150", "", "")


def test_cada_llamada_relee_el_entorno(monkeypatch):
    monkeypatch.setenv("CUOTA_DIA", "7")
    assert config.ajustes().cuota_dia == "7"
    monkeypatch.setenv("CUOTA_DIA", "9")
    assert config.ajustes().cuota_dia == "9"


def test_los_secretos_no_aparecen_en_la_representacion(monkeypatch):
    monkeypatch.setenv("PANEL_SECRETO", "valor-secreto-123456789")
    assert "valor-secreto" not in repr(config.ajustes())
