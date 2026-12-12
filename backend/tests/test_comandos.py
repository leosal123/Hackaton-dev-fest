from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import CABECERA_ADMIN, NUMERO

from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio

URL = "/api/panel/comandos"
CLAVE = "clave-0001-valida"


def stock(producto="cafe", valor=12, clave=CLAVE):
    return {"tipo": "ajustar_stock", "datos": {"producto": producto, "stock": valor}, "idempotency_key": clave}


def abono(cliente="Carlos", monto=10.0, clave=CLAVE):
    return {"tipo": "registrar_abono", "datos": {"cliente": cliente, "monto": monto}, "idempotency_key": clave}


def test_ajustar_stock_responde_el_estado_nuevo_con_la_forma_del_get(cliente_app, cabecera_dueno):
    r = cliente_app.post(URL, json=stock(valor=12), headers=cabecera_dueno)
    assert r.status_code == 200, r.text
    assert r.json()["inventario"]["cafe"]["stock"] == 12
    assert r.json()["movimientos"][0]["tipo"] == "ajuste" and r.json()["movimientos"][0]["origen"] == "panel"
    assert r.headers["cache-control"] == "no-store"
    leido = cliente_app.get("/api/panel", headers=cabecera_dueno).json()
    assert r.json().keys() == leido.keys()
    assert {**r.json(), "ahora": 0} == {**leido, "ahora": 0}


def test_ajustar_stock_acepta_los_limites_0_y_10000(cliente_app, cabecera_dueno):
    assert cliente_app.post(URL, json=stock(valor=0, clave="clave-cero-0"), headers=cabecera_dueno).status_code == 200
    r = cliente_app.post(URL, json=stock(valor=10000, clave="clave-tope-0"), headers=cabecera_dueno)
    assert r.status_code == 200 and r.json()["inventario"]["cafe"]["stock"] == 10000


def test_registrar_abono_descuenta_la_deuda_y_registra_el_movimiento(cliente_app, cabecera_dueno):
    deuda = negocio.leer(NUMERO)["fiados"]["Carlos"]
    r = cliente_app.post(URL, json=abono(monto=10.0), headers=cabecera_dueno)
    assert r.status_code == 200, r.text
    assert r.json()["fiados"]["Carlos"] == round(deuda - 10.0, 2)
    assert r.json()["movimientos"][0]["tipo"] == "abono" and r.json()["movimientos"][0]["monto"] == 10.0


def test_abono_igual_a_la_deuda_salda_al_cliente(cliente_app, cabecera_dueno):
    deuda = negocio.leer(NUMERO)["fiados"]["Carlos"]
    r = cliente_app.post(URL, json=abono(monto=deuda), headers=cabecera_dueno)
    assert r.status_code == 200 and "Carlos" not in r.json()["fiados"]


def test_abono_mayor_al_saldo_vigente_no_genera_movimiento(cliente_app, cabecera_dueno):
    deuda = negocio.leer(NUMERO)["fiados"]["Carlos"]
    assert cliente_app.post(URL, json=abono(monto=4, clave="pago-previo"), headers=cabecera_dueno).status_code == 200
    antes = negocio.leer(NUMERO)
    r = cliente_app.post(URL, json=abono(monto=deuda), headers=cabecera_dueno)
    assert r.status_code == 422
    assert "saldo vigente" in r.json()["detail"]
    despues = negocio.leer(NUMERO)
    assert despues["fiados"] == antes["fiados"]
    assert despues["movimientos"] == antes["movimientos"]


def test_clave_repetida_da_409_y_no_aplica_dos_veces(cliente_app, cabecera_dueno):
    deuda = negocio.leer(NUMERO)["fiados"]["Carlos"]
    assert cliente_app.post(URL, json=abono(monto=5.0), headers=cabecera_dueno).status_code == 200
    r = cliente_app.post(URL, json=abono(monto=5.0), headers=cabecera_dueno)
    assert r.status_code == 409
    assert negocio.leer(NUMERO)["fiados"]["Carlos"] == round(deuda - 5.0, 2)


def test_misma_clave_con_otro_cuerpo_da_422_con_el_esquema_de_validacion_y_no_aplica(cliente_app, cabecera_dueno):
    assert cliente_app.post(URL, json=stock(valor=12), headers=cabecera_dueno).status_code == 200
    antes = negocio.leer(NUMERO)
    for otro in (stock(valor=13), stock(producto="capuchino", valor=12), abono()):
        r = cliente_app.post(URL, json=otro, headers=cabecera_dueno)
        assert r.status_code == 422, r.text
        detalle = r.json()["detail"]
        assert isinstance(detalle, list) and detalle[0]["loc"] == ["body", "idempotency_key"] and {"type", "loc", "msg"} <= set(detalle[0])
    assert negocio.leer(NUMERO) == antes
    assert cliente_app.post(URL, json=stock(valor=12), headers=cabecera_dueno).status_code == 409


def test_se_guarda_clave_y_huella_sin_exponer_la_huella(cliente_app, cabecera_dueno):
    r = cliente_app.post(URL, json=abono(monto=5.0), headers=cabecera_dueno)
    guardada = negocio.leer(NUMERO)["claves_idempotencia"]
    assert len(guardada) == 1 and guardada[0]["clave"] == CLAVE and len(guardada[0]["huella"]) == 64
    assert guardada[0]["huella"] not in r.text and "huella" not in r.text


def test_la_huella_es_estable_para_el_mismo_cuerpo_y_distinta_para_otro():
    h = lambda op: negocio.huella_operacion(op)  # noqa: E731
    assert h({"tipo": "abono", "cliente": "A", "monto": 5.0}) == h({"monto": 5.0, "cliente": "A", "tipo": "abono"})
    assert h({"tipo": "abono", "cliente": "A", "monto": 5.0}) != h({"tipo": "abono", "cliente": "A", "monto": 5.01})


def test_un_comando_sin_efecto_falla_antes_de_consumir_la_clave(cliente_app, cabecera_dueno, monkeypatch):
    antes = negocio.leer(NUMERO)
    with monkeypatch.context() as parche:
        parche.setattr(negocio, "aplicar_ops", lambda est, ops, origen, *, rechazadas=None: ([], []))
        assert cliente_app.post(URL, json=stock(valor=3), headers=cabecera_dueno).status_code == 422
    assert negocio.leer(NUMERO) == antes
    assert cliente_app.post(URL, json=stock(valor=3), headers=cabecera_dueno).status_code == 200


def test_monto_acepta_enteros_y_decimales_json(cliente_app, cabecera_dueno):
    assert cliente_app.post(URL, json=abono(monto=1, clave="clave-entero-1"), headers=cabecera_dueno).status_code == 200
    assert cliente_app.post(URL, content='{"tipo":"registrar_abono","datos":{"cliente":"Carlos","monto":1.5e0},"idempotency_key":"clave-decimal"}',
                            headers={**cabecera_dueno, "content-type": "application/json"}).status_code == 200


@pytest.mark.parametrize("cuerpo", [
    stock(valor=-1), stock(valor=10001), stock(valor=1.5), stock(valor="5"), stock(valor=True), stock(valor=None),
    stock(producto=""), stock(producto="x" * 41),
    abono(monto=0), abono(monto=-3), abono(monto="diez"), abono(monto="10.5"), abono(monto=True), abono(monto=None), abono(monto=[1]), abono(monto=1_000_001), abono(monto=0.001), abono(cliente=""),
    stock(clave="corta"), stock(clave="a" * 65), stock(clave="con espacio 123"), stock(clave="ñandú-12345"), stock(clave="clave-valida\n"),
    {"tipo": "borrar_todo", "datos": {}, "idempotency_key": CLAVE},
    {"datos": {"producto": "cafe", "stock": 1}, "idempotency_key": CLAVE},
    {"tipo": "ajustar_stock", "datos": {"producto": "cafe", "stock": 1}},
    {"tipo": "ajustar_stock", "datos": {"producto": "cafe"}, "idempotency_key": CLAVE},
    {"tipo": "ajustar_stock", "datos": {"producto": "cafe", "stock": 1, "extra": 1}, "idempotency_key": CLAVE},
    {"tipo": "ajustar_stock", "datos": {"producto": "cafe", "stock": 1}, "idempotency_key": CLAVE, "tienda": "x"},
    {"tipo": "registrar_abono", "datos": {"producto": "cafe", "stock": 1}, "idempotency_key": CLAVE},
])
def test_formato_invalido_da_422_y_no_consume_nada(cliente_app, cabecera_dueno, cuerpo):
    antes = negocio.leer(NUMERO)
    assert cliente_app.post(URL, json=cuerpo, headers=cabecera_dueno).status_code == 422
    assert negocio.leer(NUMERO) == antes


def test_claves_de_8_y_64_caracteres_son_validas(cliente_app, cabecera_dueno):
    assert cliente_app.post(URL, json=stock(clave="A_b-1234"), headers=cabecera_dueno).status_code == 200
    assert cliente_app.post(URL, json=stock(clave="z" * 64), headers=cabecera_dueno).status_code == 200


def test_producto_o_cliente_inexistente_da_404(cliente_app, cabecera_dueno):
    assert cliente_app.post(URL, json=stock(producto="unicornio"), headers=cabecera_dueno).status_code == 404
    assert cliente_app.post(URL, json=abono(cliente="Nadie"), headers=cabecera_dueno).status_code == 404


def test_un_comando_fallido_no_consume_la_clave(cliente_app, cabecera_dueno):
    assert cliente_app.post(URL, json=abono(cliente="Nadie", clave="clave-reintento"), headers=cabecera_dueno).status_code == 404
    assert negocio.leer(NUMERO)["claves_idempotencia"] == []
    assert cliente_app.post(URL, json=abono(cliente="Carlos", clave="clave-reintento"), headers=cabecera_dueno).status_code == 200


def test_guarda_solo_las_ultimas_100_claves_y_nunca_las_expone(cliente_app, cabecera_dueno):
    for i in range(101):
        assert cliente_app.post(URL, json=stock(valor=i % 50, clave=f"clave-{i:04d}"), headers=cabecera_dueno).status_code == 200
    claves = negocio.leer(NUMERO)["claves_idempotencia"]
    assert [c["clave"] for c in claves] == [f"clave-{i:04d}" for i in range(1, 101)]
    assert cliente_app.post(URL, json=stock(valor=100 % 50, clave="clave-0100"), headers=cabecera_dueno).status_code == 409
    assert cliente_app.post(URL, json=stock(clave="clave-0000"), headers=cabecera_dueno).status_code == 200
    for r in (cliente_app.get("/api/panel", headers=cabecera_dueno), cliente_app.get("/api/tiendas", headers=CABECERA_ADMIN),
              cliente_app.post(URL, json=stock(clave="clave-nueva-1"), headers=cabecera_dueno)):
        assert "claves_idempotencia" not in r.text and "clave-0100" not in r.text and "huella" not in r.text


def test_reintentos_concurrentes_con_la_misma_clave_aplican_una_sola_vez(cliente_app, cabecera_dueno):
    deuda = negocio.leer(NUMERO)["fiados"]["Carlos"]
    with ThreadPoolExecutor(8) as pool:
        codigos = list(pool.map(lambda _: cliente_app.post(URL, json=abono(monto=1.0), headers=cabecera_dueno).status_code, range(8)))
    assert sorted(codigos) == [200] + [409] * 7, codigos
    assert negocio.leer(NUMERO)["fiados"]["Carlos"] == round(deuda - 1.0, 2)


def test_invalida_la_cache_del_panel_de_esa_tienda(cliente_app, cabecera_dueno):
    assert cliente_app.get("/api/panel", headers=cabecera_dueno).json()["inventario"]["cafe"]["stock"] != 7
    assert cliente_app.post(URL, json=stock(valor=7), headers=cabecera_dueno).status_code == 200
    assert cliente_app.get("/api/panel", headers=cabecera_dueno).json()["inventario"]["cafe"]["stock"] == 7


def test_el_estado_del_comando_no_toca_otros_campos(cliente_app, cabecera_dueno):
    antes = negocio.leer(NUMERO)
    cliente_app.post(URL, json=stock(valor=3), headers=cabecera_dueno)
    despues = negocio.leer(NUMERO)
    assert despues["perfil"] == antes["perfil"] and despues["fiados"] == antes["fiados"] and despues["chat"] == antes["chat"]


def test_sin_credenciales_da_401_aunque_el_cuerpo_sea_invalido(cliente_app, tienda_lista):
    assert cliente_app.post(URL, json=stock()).status_code == 401
    assert cliente_app.post(URL, json={"tipo": "x"}).status_code == 401
    assert cliente_app.post(URL, json=stock(), headers={"x-panel-clave": "mala"}).status_code == 401
    assert cliente_app.post(URL, json=stock(), headers={"x-panel-token": "falso.firma"}).status_code == 401
    assert cliente_app.post(URL, json=stock(), headers={"x-panel-clave": "ñ".encode()}).status_code == 401
    assert negocio.leer(NUMERO)["inventario"]["cafe"]["stock"] != 12


def test_token_revocado_da_401_y_no_aplica(cliente_app, cabecera_dueno):
    negocio.transaccion(NUMERO, lambda e: e.__setitem__("panel_gen", 1))
    assert cliente_app.post(URL, json=stock(), headers=cabecera_dueno).status_code == 401
    assert negocio.leer(NUMERO)["claves_idempotencia"] == []


def test_token_de_una_tienda_inexistente_da_401_y_no_la_crea(cliente_app, tienda_lista):
    token = acceso.crear_token("51988888888", 0)
    assert cliente_app.post(URL, json=stock(), headers={"x-panel-token": token}).status_code == 401
    assert negocio.leer("51988888888") is None


def test_equipo_aplica_sobre_la_tienda_por_defecto_y_sobre_la_indicada_con_tienda(cliente_app, tienda_lista):
    r = cliente_app.post(URL, json=stock(valor=4, clave="clave-equipo-1"), headers=CABECERA_ADMIN)
    assert r.status_code == 200 and r.json()["modo"] == "admin" and r.json()["inventario"]["cafe"]["stock"] == 4
    otra = "51911111111"
    negocio.transaccion(otra, lambda e: (negocio.aplicar_rubro(e, "bodega"), e["perfil"].update(nombre="Otra", etapa="listo")))
    id_otra = acceso.id_publico(otra)
    r = cliente_app.post(URL, params={"tienda": id_otra}, json=stock(producto="arroz", valor=9, clave="clave-equipo-2"), headers=CABECERA_ADMIN)
    assert r.status_code == 200 and r.json()["id"] == id_otra and negocio.leer(otra)["inventario"]["arroz"]["stock"] == 9
    assert negocio.leer(NUMERO)["inventario"]["cafe"]["stock"] == 4


def test_equipo_con_tienda_inexistente_da_404(cliente_app, tienda_lista):
    assert cliente_app.post(URL, params={"tienda": "inexistente"}, json=stock(), headers=CABECERA_ADMIN).status_code == 404


def test_el_dueno_ignora_tienda_y_solo_toca_la_suya(cliente_app, cabecera_dueno):
    otra = "51911111111"
    negocio.transaccion(otra, lambda e: (negocio.aplicar_rubro(e, "bodega"), e["perfil"].update(nombre="Otra", etapa="listo")))
    r = cliente_app.post(URL, params={"tienda": acceso.id_publico(otra)}, json=stock(valor=2), headers=cabecera_dueno)
    assert r.status_code == 200 and r.json()["id"] == acceso.id_publico(NUMERO)
    assert negocio.leer(otra)["claves_idempotencia"] == []


def test_los_fallos_del_post_cuentan_en_el_mismo_limite_por_ip(cliente_app, tienda_lista):
    ip = {"x-forwarded-for": "203.0.113.7"}
    codigos = [cliente_app.post(URL, json=stock(), headers={**ip, "x-panel-clave": "mala"}).status_code for _ in range(22)]
    assert codigos[:20] == [401] * 20 and codigos[20:] == [429] * 2
    assert cliente_app.get("/api/panel", headers={**ip, "x-panel-clave": "mala"}).status_code == 429
    assert cliente_app.post(URL, json=stock(), headers={**ip, **CABECERA_ADMIN}).status_code == 200


def test_estados_antiguos_sin_claves_se_normalizan():
    assert negocio.normalizar({"perfil": {}})["claves_idempotencia"] == [] and negocio.estado_inicial()["claves_idempotencia"] == []
