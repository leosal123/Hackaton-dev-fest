from types import SimpleNamespace

import pytest
from conftest import NUMERO

from app.modules.agentes import application as agente
from app.modules.negocio import application as negocio
from app.modules.whatsapp import application as whatsapp


@pytest.fixture
def enviar_boleta(tienda_lista, chat, enviados, gemini, monkeypatch):
    async def descargar_media_falso(_):
        return b"imagen simulada", "image/jpeg"

    monkeypatch.setattr(whatsapp, "descargar_media", descargar_media_falso)

    def enviar(total, items):
        catalogo = negocio.leer(NUMERO)["inventario"]
        llamada = SimpleNamespace(name="consultar_tipo_boleta", args={
            "comercio": "Comercio de prueba", "total": total, "resumen": "Detalle de prueba",
            "sugerencia": "compra", "items": items,
        })
        resultado = agente.validar([llamada], catalogo)
        gemini.respuestas.append({**resultado, "modelo": "falso", "ms": 1})
        chat.post(type="image", image={"id": "imagen-falsa"})
        assert enviados[-1][0] == "botones"

    return enviar


@pytest.mark.parametrize(("indice", "detalle"), [(0, "15.00"), (2, "60.00")])
def test_boleta_con_total_distinto_no_cambia_movimientos_ni_inventario(indice, detalle, enviar_boleta, chat, enviados):
    enviar_boleta(120.50, [{"producto": "cafe", "cantidad": 10, "costo_unitario": 1.50}])
    antes = negocio.leer(NUMERO)

    chat.boton(enviados[-1][2][indice][0])

    mensaje = enviados[-1][1]
    assert "120.50" in mensaje and detalle in mensaje and "Reenvía" in mensaje
    despues = negocio.leer(NUMERO)
    assert despues["movimientos"] == antes["movimientos"]
    assert despues["inventario"] == antes["inventario"]


@pytest.mark.parametrize(("indice", "costo_unitario", "total", "tipo", "delta_stock", "costo_final"), [
    (0, 1.50, 15.00, "compra", 10, 1.50),
    (0, None, 18.00, "compra", 10, 1.80),
    (2, 1.50, 60.00, "venta", -10, 1.80),
])
def test_boleta_coherente_se_registra_una_sola_vez(indice, costo_unitario, total, tipo, delta_stock, costo_final, enviar_boleta, chat, enviados):
    enviar_boleta(total, [{"producto": "cafe", "cantidad": 10, "costo_unitario": costo_unitario}])
    antes = negocio.leer(NUMERO)
    boton = enviados[-1][2][indice][0]

    chat.boton(boton)
    chat.boton(boton)

    despues = negocio.leer(NUMERO)
    assert despues["movimientos"][1:] == antes["movimientos"]
    assert despues["movimientos"][0]["monto"] == total
    assert despues["movimientos"][0]["tipo"] == tipo
    assert despues["inventario"]["cafe"]["stock"] == antes["inventario"]["cafe"]["stock"] + delta_stock
    assert despues["inventario"]["cafe"]["costo"] == costo_final


@pytest.mark.parametrize(("total", "valido"), [(0.30, True), (0.31, False)])
def test_boleta_de_compra_concilia_al_centimo(total, valido, enviar_boleta, chat, enviados):
    enviar_boleta(total, [{"producto": "cafe", "cantidad": 1, "costo_unitario": 0.10}, {"producto": "cafe", "cantidad": 2}])
    antes = negocio.leer(NUMERO)

    chat.boton(enviados[-1][2][0][0])

    despues = negocio.leer(NUMERO)
    if valido:
        assert despues["movimientos"][1:] == antes["movimientos"]
        assert despues["movimientos"][0]["monto"] == 0.30
        assert despues["inventario"]["cafe"]["costo"] == 0.10
        assert despues["inventario"]["cafe"]["stock"] == antes["inventario"]["cafe"]["stock"] + 3
    else:
        assert "0.30" in enviados[-1][1] and "0.31" in enviados[-1][1]
        assert despues["movimientos"] == antes["movimientos"]
        assert despues["inventario"] == antes["inventario"]


@pytest.mark.parametrize(("indice", "items"), [
    (0, [{"producto": "fuera_del_catalogo", "cantidad": 1}]),
    (2, [{"producto": "cafe", "cantidad": 10}, {"producto": "cafe"}]),
    (2, [{"producto": "cafe", "cantidad": 9.6}]),
    (2, [{"producto": "cafe", "cantidad": 10}, {"producto": "fuera_del_catalogo", "cantidad": 1}]),
])
def test_boleta_con_lineas_descartadas_no_registra(indice, items, enviar_boleta, chat, enviados):
    enviar_boleta(60.00, items)
    antes = negocio.leer(NUMERO)

    chat.boton(enviados[-1][2][indice][0])

    mensaje = enviados[-1][1]
    assert "cantidades completas" in mensaje and "Reenvía" in mensaje
    despues = negocio.leer(NUMERO)
    assert despues["movimientos"] == antes["movimientos"]
    assert despues["inventario"] == antes["inventario"]


def test_boleta_revisa_el_catalogo_actual_al_confirmar(enviar_boleta, chat, enviados):
    enviar_boleta(60.00, [{"producto": "cafe", "cantidad": 10}])
    negocio.transaccion(NUMERO, lambda estado: estado["inventario"].pop("cafe"))
    antes = negocio.leer(NUMERO)

    chat.boton(enviados[-1][2][2][0])

    assert "productos del catálogo" in enviados[-1][1]
    despues = negocio.leer(NUMERO)
    assert despues["movimientos"] == antes["movimientos"]
    assert despues["inventario"] == antes["inventario"]


@pytest.mark.parametrize(("indice", "items", "tipo"), [
    (0, [], "gasto"),
    (1, [{"producto": "fuera_del_catalogo"}], "gasto"),
    (2, [], "venta"),
])
def test_boleta_sin_detalle_o_elegida_como_gasto_registra_el_total(indice, items, tipo, enviar_boleta, chat, enviados):
    enviar_boleta(120.50, items)
    antes = negocio.leer(NUMERO)

    chat.boton(enviados[-1][2][indice][0])

    despues = negocio.leer(NUMERO)
    assert despues["movimientos"][1:] == antes["movimientos"]
    assert despues["movimientos"][0]["monto"] == 120.50
    assert despues["movimientos"][0]["tipo"] == tipo
    assert despues["inventario"] == antes["inventario"]


@pytest.mark.parametrize("total", [120.50, None, False])
def test_una_compra_directa_en_foto_no_se_contabiliza_antes_de_conciliar(total, tienda_lista, chat, enviados, gemini, monkeypatch):
    async def foto(_):
        return b"imagen simulada", "image/jpeg"

    monkeypatch.setattr(whatsapp, "descargar_media", foto)
    antes = negocio.leer(NUMERO)
    resultado = agente.validar([
        SimpleNamespace(name="registrar_compra", args={
            "proveedor": "Proveedor", "total": total,
            "items": [{"producto": "cafe", "cantidad": 10, "costo_unitario": 1.50}],
        }),
        SimpleNamespace(name="responder", args={"mensaje": "Compra registrada"}),
    ], antes["inventario"], es_foto=True)
    assert not resultado["operaciones"]
    gemini.respuestas.append(resultado)
    chat.post(type="image", image={"id": "foto", "caption": "Es una compra"})
    if total:
        assert enviados[-1][0] == "botones"
        chat.boton(enviados[-1][2][0][0])
    assert "No registré la boleta" in enviados[-1][1]
    despues = negocio.leer(NUMERO)
    assert despues["movimientos"] == antes["movimientos"]
    assert despues["inventario"] == antes["inventario"]


def test_boleta_y_operaciones_simultaneas_solo_proponen_confirmacion():
    resultado = agente.validar([
        SimpleNamespace(name="registrar_venta", args={"producto": "cafe", "cantidad": 2}),
        SimpleNamespace(name="consultar_tipo_boleta", args={"total": 12.00, "sugerencia": "venta"}),
    ], {"cafe": {"precio": 6.00}})
    assert resultado["boleta"]["total"] == 12.00
    assert resultado["operaciones"] == []
