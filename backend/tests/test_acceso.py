import hashlib
import hmac

import pytest
from conftest import CABECERA_ADMIN, NUMERO

from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio
from app.modules.panel import application as panel_api

URL = "/api/panel/comandos"
COMANDO = {"tipo": "ajustar_stock", "datos": {"producto": "cafe", "stock": 4}, "idempotency_key": "clave-sin-secreto-1"}


def test_el_id_publico_con_secreto_valido_no_cambia():
    esperado = hmac.new(b"secreto-de-panel-muy-largo-123456", f"id:{NUMERO}".encode(), hashlib.sha256).hexdigest()[:12]
    assert acceso.id_publico(NUMERO) == esperado


@pytest.mark.parametrize("secreto", [None, "", "   ", "corto-15-bytes!"])
def test_id_publico_falla_cerrado_si_el_secreto_falta_o_es_corto(monkeypatch, secreto):
    if secreto is None:
        monkeypatch.delenv("PANEL_SECRETO")
    else:
        monkeypatch.setenv("PANEL_SECRETO", secreto)
    with pytest.raises(acceso.SecretoNoConfigurado):
        acceso.id_publico(NUMERO)


def test_el_secreto_de_16_bytes_es_valido(monkeypatch):
    monkeypatch.setenv("PANEL_SECRETO", "a" * 16)
    assert len(acceso.id_publico(NUMERO)) == 12


@pytest.mark.parametrize("metodo,ruta,cuerpo", [("get", "/api/panel", None), ("get", "/api/tiendas", None), ("post", URL, COMANDO)])
def test_sin_secreto_el_panel_responde_503_sin_contar_fallos_de_autenticacion(cliente_app, tienda_lista, monkeypatch, metodo, ruta, cuerpo):
    monkeypatch.delenv("PANEL_SECRETO")
    r = getattr(cliente_app, metodo)(ruta, headers=CABECERA_ADMIN, **({"json": cuerpo} if cuerpo else {}))
    assert r.status_code == 503 and "PANEL_SECRETO" in r.json()["detail"]
    assert not panel_api._fallos_ip and not panel_api._fallos_global


def test_sin_secreto_un_comando_no_se_aplica(cliente_app, tienda_lista, monkeypatch):
    antes = negocio.leer(NUMERO)
    monkeypatch.delenv("PANEL_SECRETO")
    assert cliente_app.post(URL, headers=CABECERA_ADMIN, json=COMANDO).status_code == 503
    assert negocio.leer(NUMERO) == antes


def test_una_clave_de_equipo_incorrecta_sigue_dando_401_y_contando(cliente_app, tienda_lista):
    assert cliente_app.get("/api/tiendas", headers={"x-panel-clave": "otra"}).status_code == 401
    assert sum(len(q) for q in panel_api._fallos_ip.values()) == 1
