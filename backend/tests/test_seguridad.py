"""Pruebas de seguridad: cabeceras, límites de intentos, enlaces de dueño, reinicio y CSP.

Se ejecutan con pytest, sin red:
    uv run --project backend pytest backend
"""
import os
import time

import pytest
from conftest import CABECERA_ADMIN, NUMERO

from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio
from app.modules.panel import application as panel_api
from app.modules.whatsapp import application as whatsapp

N = NUMERO
OK = CABECERA_ADMIN

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def test_cabeceras_no_ascii_del_panel_dan_401_nunca_500(cliente_app):
    # --- 1) Cabeceras con texto no ASCII -> 401/403, nunca 500 (TestClient relanza las excepciones del servidor)
    c = cliente_app
    assert c.get("/api/panel", headers={"x-panel-clave": "contraseña-ñ".encode()}).status_code == 401
    assert c.get("/api/panel", headers={"x-panel-token": "ñandú.firmañ".encode()}).status_code == 401
    assert c.get("/api/tiendas", headers={"x-panel-clave": "ñ".encode()}).status_code == 401
    assert acceso.leer_token("ñandú.firmañ") is None and acceso.leer_token("abc.ñ") is None


def test_cabeceras_no_ascii_del_webhook_dan_403_nunca_500(cliente_app):
    c = cliente_app
    assert c.post("/webhook/whatsapp", content=b"{}", headers={"x-hub-signature-256": "sha256=ñ".encode()}).status_code == 403
    assert c.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "ñ", "hub.challenge": "1"}).status_code == 403
    assert c.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "tok-test", "hub.challenge": "42"}).text == "42"


def test_tienda_con_texto_no_ascii_da_404(cliente_app):
    assert cliente_app.get("/api/panel?tienda=ñandú", headers=OK).status_code == 404  # compare_digest de la tienda con texto no ASCII


def test_limite_de_fallos_por_ip(cliente_app):
    # --- 2) Límite por IP: 25 fallos de A -> 429; B con la clave correcta -> 200; A con la clave correcta también (un acierto nunca se bloquea)
    c = cliente_app
    A, B = {"x-forwarded-for": "203.0.113.7, 10.0.0.1"}, {"x-forwarded-for": "198.51.100.9"}
    cods = [c.get("/api/panel", headers={**A, "x-panel-clave": "mala"}).status_code for _ in range(25)]
    assert cods[:20] == [401] * 20 and cods[20:] == [429] * 5, cods
    assert c.get("/api/panel", headers={**B, **OK}).status_code == 200
    assert c.get("/api/panel", headers={**A, **OK}).status_code == 200
    assert c.get("/api/panel", headers={**B, "x-panel-clave": "mala"}).status_code == 401  # B no heredó los fallos de A
    # otra IP sin X-Forwarded-For (request.client.host) cuenta aparte
    assert c.get("/api/panel", headers={"x-panel-clave": "mala"}).status_code == 401


def test_la_ventana_de_60_segundos_libera_la_ip(cliente_app):
    # la ventana es de 60 s: envejecer las entradas libera la IP
    c = cliente_app
    A = {"x-forwarded-for": "203.0.113.7, 10.0.0.1"}
    cods = [c.get("/api/panel", headers={**A, "x-panel-clave": "mala"}).status_code for _ in range(25)]
    assert cods[:20] == [401] * 20 and cods[20:] == [429] * 5, cods
    for q in panel_api._fallos_ip.values():
        q.clear()
    panel_api._fallos_global.clear()
    assert c.get("/api/panel", headers={**A, "x-panel-clave": "mala"}).status_code == 401


def test_techo_global_de_fallos_y_memoria_acotada(cliente_app):
    # techo global (300/min) solo para fallos, y la memoria no crece sin límite
    c = cliente_app
    for i in range(300):
        assert c.get("/api/panel", headers={"x-forwarded-for": f"10.1.{i // 250}.{i % 250}", "x-panel-clave": "mala"}).status_code == 401
    assert c.get("/api/panel", headers={"x-forwarded-for": "10.9.9.9", "x-panel-clave": "mala"}).status_code == 429
    assert c.get("/api/panel", headers={"x-forwarded-for": "10.9.9.9", **OK}).status_code == 200  # el acierto pasa aunque el techo global esté lleno
    assert len(panel_api._fallos_ip) <= 301, len(panel_api._fallos_ip)
    # las entradas viejas se limpian: con todo vencido, un fallo nuevo deja solo su propia IP
    for q in panel_api._fallos_ip.values():
        q.clear()
    panel_api._fallos_global.clear()
    c.get("/api/panel", headers={"x-forwarded-for": "10.7.7.7", "x-panel-clave": "mala"})
    assert list(panel_api._fallos_ip) == ["10.7.7.7"], list(panel_api._fallos_ip)


@pytest.fixture
def tienda_coffepe(chat_app, enviados):
    chat_app.texto("Hola")
    chat_app.lista("rubro:cafeteria")
    chat_app.texto("Se llama CoffePe")
    return chat_app


def test_onboarding_limpia_el_nombre_del_negocio(tienda_coffepe, enviados):
    # --- 3) Webhook: /reiniciar y onboarding
    assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe" and negocio.leer(N)["perfil"]["etapa"] == "listo", negocio.leer(N)["perfil"]
    assert "*CoffePe*" in enviados[-1][1], enviados[-1]


def test_reiniciar_confirmado_sin_pedido_previo_no_borra(tienda_coffepe, enviados):
    # prefijo solo / vacío: pide el nombre otra vez y sigue en la etapa «nombre»
    tienda_coffepe.boton("reiniciar:si")  # sin /reiniciar previo: NO borra
    assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe" and "venció" in enviados[-1][1], enviados[-1]


def test_reiniciar_con_pedido_vencido_no_borra_y_se_consume(tienda_coffepe, enviados):
    chat = tienda_coffepe
    chat.texto("/reiniciar")
    assert negocio.leer(N)["pendiente_reinicio"]
    # pedido vencido (>5 min): no borra y se consume
    negocio.transaccion(N, lambda e: e.__setitem__("pendiente_reinicio", int(time.time() * 1000) - 6 * 60 * 1000))
    chat.boton("reiniciar:si")
    assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe" and "venció" in enviados[-1][1] and negocio.leer(N)["pendiente_reinicio"] is None


def test_reiniciar_con_pedido_reciente_borra_y_el_onboarding_continua(tienda_coffepe):
    chat = tienda_coffepe
    # pedido a 4 min: sí borra; luego no hereda el campo y un segundo «sí» ya no borra
    chat.texto("/reiniciar")
    negocio.transaccion(N, lambda e: e.__setitem__("pendiente_reinicio", int(time.time() * 1000) - 4 * 60 * 1000))
    chat.boton("reiniciar:si")
    est = negocio.leer(N)
    assert est["perfil"]["etapa"] == "rubro" and est["pendiente_reinicio"] is None, est["perfil"]
    chat.lista("rubro:bodega")
    chat.texto("«Mi negocio es Bodega Doña Rosa».")
    assert negocio.leer(N)["perfil"]["nombre"] == "Bodega Doña Rosa", negocio.leer(N)["perfil"]


def test_estados_guardados_sin_pendiente_reinicio_no_rompen():
    # estados guardados sin el campo no rompen
    assert negocio.normalizar({"perfil": {}})["pendiente_reinicio"] is None and negocio.estado_inicial()["pendiente_reinicio"] is None


def test_limpieza_del_nombre():
    # limpieza del nombre
    L = whatsapp.limpiar_nombre
    assert L("Se llama CoffePe") == "CoffePe" and L("SE LLAMÁ  Café Don Pepe.") == "Café Don Pepe" and L("Nombre: Ñandú") == "Ñandú"
    assert L("El nombre es \"Panadería X\"") == "Panadería X" and L("somos Los Tres") == "Los Tres" and L("es Mype") == "Mype"
    assert L("Espresso Bar") == "Espresso Bar" and L("Bodega S.A.") == "Bodega S.A." and L("Éste es") == "Éste es"
    assert L("Se llama") == "" and L("   ") == "" and L("es.") == "" and len(L("x" * 200)) == 60


def test_nombre_ilegible_se_vuelve_a_pedir(tienda_coffepe, enviados):
    negocio.transaccion("51900000001", lambda e: negocio.aplicar_rubro(e, "otro"))
    tienda_coffepe.texto("se llama")
    assert negocio.leer(N)["perfil"]["etapa"] == "nombre" and "No logré leer" in enviados[-1][1], enviados[-1]
    tienda_coffepe.texto("Se llama CoffePe")
    assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe"


def test_api_mensaje_falla_cerrado(cliente_app, monkeypatch):
    # --- 4) /api/mensaje falla cerrado
    c = cliente_app
    assert "ENABLE_DEMO_API" not in os.environ
    assert c.post("/api/mensaje", data={"texto": "hola", "contexto": "{}"}).status_code == 404
    monkeypatch.setenv("ENABLE_DEMO_API", "0")
    assert c.post("/api/mensaje", data={"texto": "hola"}).status_code == 404
    monkeypatch.setenv("ENABLE_DEMO_API", "1")
    assert c.post("/api/mensaje", data={"texto": "x" * 2000}).status_code == 413  # habilitado: llega a la validación
    monkeypatch.delenv("ENABLE_DEMO_API")
    assert c.post("/api/mensaje", data={"texto": "hola"}).status_code == 404


@pytest.mark.parametrize("ruta", ["/panel.html", "/panel.js", "/Panel.html", "/./panel.html"])
def test_el_panel_lleva_content_security_policy(cliente_app, ruta):
    # --- 5) Cabeceras de seguridad
    r = cliente_app.get(ruta)
    assert r.headers.get("content-security-policy") == CSP, (ruta, r.status_code, dict(r.headers))


@pytest.mark.parametrize("ruta", ["/privacidad.html", "/", "/index.html", "/api/salud", "/api/panel", "/webhook/whatsapp"])
def test_el_resto_de_rutas_no_lleva_csp_pero_si_cabeceras_basicas(cliente_app, ruta):
    r = cliente_app.get(ruta)
    assert "content-security-policy" not in r.headers, ruta
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["referrer-policy"] == "no-referrer" and r.headers["x-frame-options"] == "DENY", (ruta, dict(r.headers))


def test_las_cabeceras_no_rompen_el_json_ni_el_panel_estatico(cliente_app):
    c = cliente_app
    assert c.get("/api/salud").json()["ok"] is True and c.get("/api/panel", headers=OK).json() is not None  # el JSON no se rompe
    assert c.get("/panel.html").status_code == 200


def test_el_tope_de_tiendas_invalida_la_cache_al_crear_una_tienda(monkeypatch):
    # --- 6) Tope de tiendas más preciso: la caché de contar() se invalida al crear una tienda
    monkeypatch.setenv("REGISTRO_ABIERTO", "1")
    monkeypatch.setenv("MAX_TIENDAS", "4")
    negocio._cache_conteo.update(ts=0.0, n=0)
    n0 = negocio.contar()
    assert negocio._cache_conteo["ts"] > 0
    negocio.transaccion("51966666666", lambda e: None)
    assert negocio._cache_conteo["ts"] == 0.0 and negocio.contar() == n0 + 1
    negocio.transaccion("51966666666", lambda e: None)
    assert negocio._cache_conteo["ts"] > 0  # una tienda existente no invalida
