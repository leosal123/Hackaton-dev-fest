"""Pruebas del flujo de WhatsApp: alta de tienda, registro de ventas, boletas, panel y reinicio.

Se ejecutan con pytest, sin red ni Gemini real (todo se simula):
    uv run --project backend pytest backend
"""
import json
import types as T

import pytest
from conftest import CABECERA_ADMIN, CLAVE_PANEL, NUMERO

from app.modules.acceso import application as acceso
from app.modules.agentes import application as agente
from app.modules.negocio import application as negocio
from app.modules.panel import application as panel_api
from app.modules.whatsapp import application as whatsapp

N = NUMERO

RESPUESTA_VENTA = {
    "intencion": "venta", "respuesta": "Listo", "operaciones": [{"tipo": "venta", "producto": "capuchino", "cantidad": 4}], "confirmacion": None, "boleta": None,
    "llamadas": [{"nombre": "registrar_venta", "args": {"producto": "capuchino", "cantidad": 4}}], "modelo": "m", "ms": 10, "transcripcion": "",
}


def llamada(n, /, **args):
    return T.SimpleNamespace(name=n, args=args)


@pytest.fixture
def tienda_cafe(chat, enviados):
    chat.texto("Hola")
    chat.lista("rubro:cafeteria")
    chat.texto("Café Don Pepe")
    enviados.clear()


@pytest.fixture
def tienda_con_venta(tienda_cafe, chat, gemini):
    gemini.respuestas.append(RESPUESTA_VENTA)
    chat.texto("vendí 4 capuchinos")


@pytest.fixture
def tienda_simulada(tienda_cafe):
    negocio.transaccion("51911111111", lambda e: (negocio.aplicar_rubro(e, "bodega"), e["perfil"].update(nombre="Bodega Doña Rosa", etapa="listo"), e.__setitem__("demo", True)))
    panel_api._cache.clear()


def test_onboarding_saludo_rubro_y_nombre(chat, enviados):
    # 1) Onboarding: saludo -> lista de rubros
    chat.texto("Hola")
    assert enviados[-1][0] == "lista" and len(enviados[-1][2]) == 6, enviados[-1]
    # texto libre en etapa rubro se entiende por palabra clave ("café")
    chat.lista("rubro:cafeteria")
    assert "cómo se llama" in enviados[-1][1].lower()
    est = negocio.leer(N)
    assert est["perfil"]["etapa"] == "nombre" and "capuchino" in est["inventario"]
    # nombre del negocio
    chat.texto("Café Don Pepe")
    assert "Café Don Pepe" in enviados[-1][1] and "capuchinos" in enviados[-1][1]
    assert negocio.leer(N)["perfil"]["etapa"] == "listo"


def test_venta_con_rubro_en_el_contexto_de_la_ia(tienda_cafe, chat, enviados, gemini):
    # 2) Venta con rubro en el contexto de la IA
    gemini.respuestas.append(RESPUESTA_VENTA)
    chat.texto("vendí 4 capuchinos")
    assert gemini.perfil["rubro_nombre"] == "Cafetería / restaurante" and gemini.perfil["nombre"] == "Café Don Pepe"
    assert "4 × Capuchino = S/ 36.00" in enviados[-1][1], enviados[-1]
    assert negocio.leer(N)["traza"][0]["operaciones_guardadas"] == 1


@pytest.mark.parametrize(("cliente", "monto", "saldo", "guardadas", "aviso"), [
    ("Rosa", 4, 6, 1, "saldo pendiente"),
    ("Rosa", 10, 0, 1, "saldo pendiente"),
    ("Rosa", 25, 10, 0, "saldo vigente"),
    ("Nadie", 4, 10, 0, "no tiene una deuda"),
])
def test_abono_evalua_el_saldo_actual_y_registra_solo_el_exito(tienda_cafe, chat, gemini, enviados, cliente, monto, saldo, guardadas, aviso):
    negocio.transaccion(N, lambda e: e["fiados"].update(Rosa=10))
    gemini.respuestas.append({
        "intencion": "abono",
        "operaciones": [{"tipo": "abono", "cliente": cliente, "monto": monto}],
        "llamadas": [{"nombre": "registrar_abono", "args": {"cliente": cliente, "monto": monto}}],
    })
    chat.texto(f"{cliente} pagó {monto}")
    est = negocio.leer(N)
    assert est["fiados"].get("Rosa", 0) == saldo
    assert len(est["movimientos"]) == guardadas
    assert est["traza"][0]["operaciones_guardadas"] == guardadas
    assert aviso in enviados[-1][1]


@pytest.fixture
def enviar_boleta(chat, enviados, gemini, monkeypatch):
    async def descargar_media_falso(mid):
        return b"x", "image/jpeg"

    monkeypatch.setattr(whatsapp, "descargar_media", descargar_media_falso)

    def enviar(comercio, total, sugerencia, items, resumen=""):
        gemini.respuestas.append({
            "intencion": "otro", "respuesta": "", "operaciones": [], "confirmacion": None,
            "transcripcion": "BOLETA", "llamadas": [], "modelo": "m", "ms": 10,
            "boleta": {"comercio": comercio, "total": total, "resumen": resumen, "sugerencia": sugerencia, "items": items},
        })
        chat.post(type="image", image={"id": "IMG"})
        tipo, pregunta, botones = enviados[-1]
        assert tipo == "botones"
        return pregunta, {titulo: codigo for codigo, titulo in botones}

    return enviar


def test_foto_de_boleta_pregunta_tipo_y_se_registra_como_compra(tienda_cafe, chat, enviados, enviar_boleta):
    pregunta, botones = enviar_boleta("Makro", 15, "compra", [{"producto": "cafe", "cantidad": 10, "costo_unit": 1.5}], "Insumos")
    assert "Makro" in pregunta and "compra" in pregunta
    assert list(botones) == ["Compra (stock)", "Gasto del negocio", "Fue una venta"]
    compra = botones["Compra (stock)"]
    chat.boton(compra)
    assert "Compra a Makro" in enviados[-1][1], enviados[-1]
    assert negocio.leer(N)["inventario"]["cafe"]["stock"] == 70
    chat.boton(compra)
    assert "ya no está pendiente" in enviados[-1][1]
    assert negocio.leer(N)["inventario"]["cafe"]["stock"] == 70


def test_boleta_como_venta_sin_items_del_catalogo_ingresa_por_el_total(tienda_cafe, chat, enviados, enviar_boleta):
    _, botones = enviar_boleta("Café Don Pepe", 30.0, "venta", [], "2 tostadas")
    chat.boton(botones["Fue una venta"])
    assert "Venta: 2 tostadas = S/ 30.00" in enviados[-1][1], enviados[-1]


def test_boton_de_una_boleta_anterior_no_registra_ni_consume_la_nueva(tienda_cafe, chat, enviados, enviar_boleta):
    _, botones_anteriores = enviar_boleta("Comercio A", 10, "gasto", [])
    _, botones_actuales = enviar_boleta("Comercio B", 25, "gasto", [])
    anterior = botones_anteriores["Gasto del negocio"]
    actual = botones_actuales["Gasto del negocio"]
    assert anterior != actual
    pendiente = negocio.leer(N)["pendiente"]

    chat.boton(anterior)
    assert "ya no está pendiente" in enviados[-1][1]
    estado = negocio.leer(N)
    assert estado["pendiente"] == pendiente and not estado["movimientos"]

    chat.boton(actual)
    assert "Gasto: Comercio B = S/ 25.00" in enviados[-1][1]
    chat.boton(actual)
    assert "ya no está pendiente" in enviados[-1][1]
    estado = negocio.leer(N)
    assert estado["pendiente"] is None
    assert [(m["tipo"], m["monto"]) for m in estado["movimientos"]] == [("gasto", 25)]


def test_aclaracion_de_producto_valida_propuesta_y_opcion_antes_de_registrar(tienda_cafe, chat, enviados, gemini):
    catalogo = negocio.leer(N)["inventario"]
    opciones = [{"etiqueta": "Capuchino", "producto": "capuchino"}, {"etiqueta": "Latte", "producto": "latte"}]
    for cantidad in (1, 3):
        gemini.respuestas.append(agente.validar([
            llamada("pedir_confirmacion", pregunta="¿Qué café vendiste?", tipo_operacion="venta", cantidad=cantidad, opciones=opciones),
        ], catalogo))
    chat.texto("Vendí un café")
    tipo, _, botones = enviados[-1]
    assert tipo == "botones"
    anterior = botones[0][0]
    chat.texto("Vendí tres cafés")
    tipo, _, botones = enviados[-1]
    assert tipo == "botones"
    actual = botones[1][0]
    prefijo, referencia, _ = actual.split(":")
    pendiente = negocio.leer(N)["pendiente"]

    for invalido in (anterior, "conf:0", f"{prefijo}:{referencia}:-1", f"{prefijo}:{referencia}:2", f"bol:{referencia}:gasto"):
        chat.boton(invalido)
        assert "ya no está" in enviados[-1][1]
        estado = negocio.leer(N)
        assert estado["pendiente"] == pendiente and not estado["movimientos"]

    chat.boton(actual)
    assert "3 × Latte = S/ 30.00" in enviados[-1][1]
    estado = negocio.leer(N)
    assert estado["pendiente"] is None
    assert [(m["producto"], m["cantidad"]) for m in estado["movimientos"]] == [("latte", 3)]


def test_producto_nuevo_se_crea_antes_de_la_venta_que_lo_usa():
    # 5) Producto nuevo: validar() con llamadas del modelo (la venta llega ANTES que crear_producto)
    v = agente.validar([llamada("registrar_venta", producto="flat_white", cantidad=2), llamada("crear_producto", nombre="Flat White", unidad="taza", precio_venta=11, costo=3),
                      llamada("responder", mensaje="ok", intencion="venta", transcripcion="")], {"cafe": {}})
    assert [o["tipo"] for o in v["operaciones"]] == ["producto_nuevo", "venta"] and v["operaciones"][0]["producto"] == "flat_white", v
    e = negocio.estado_inicial("otro")
    lin, al = negocio.aplicar_ops(e, v["operaciones"], "texto")
    assert e["inventario"]["flat_white"]["stock"] == 0 and not al and any("Flat White" in x for x in lin), (lin, al)


def test_boleta_invalida_sin_total_se_descarta():
    # boleta inválida (sin total) se descarta
    v = agente.validar([llamada("consultar_tipo_boleta", comercio="X", total=0, sugerencia="compra")], {})
    assert v["boleta"] is None and v["descartadas"]


def test_panel_en_vivo_exige_clave_y_no_expone_el_telefono(tienda_con_venta, cliente_webhook):
    # 6) Panel en vivo
    c = cliente_webhook
    assert c.get("/api/panel").status_code == 401
    assert c.get("/api/panel", headers={"x-panel-clave": "mala"}).status_code == 401
    r = c.get("/api/panel", headers={"x-panel-clave": CLAVE_PANEL})
    d = r.json()
    assert r.status_code == 200 and d["perfil"]["nombre"] == "Café Don Pepe" and d["telefono"].startswith("+51 9") and N not in json.dumps(d), d.get("telefono")
    assert len(d["chat"]) >= 6 and d["chat"][-1]["rol"] == "bot" and d["traza"] and "vistos" not in d


def test_enlace_personal_al_panel_con_token_firmado(tienda_cafe, chat, enviados, cliente_webhook):
    # 7) Enlace personal al panel (token firmado)
    c = cliente_webhook
    enviados.clear()
    chat.texto("panel")
    msg = enviados[-1][1]
    assert "https://frontend.example.invalid/#t=" in msg, msg
    tok = msg.split("#t=")[1].split()[0]
    d = acceso.leer_token(tok)
    assert d and d["n"] == N and d["g"] == 0, d
    # el espejo del panel NO contiene el enlace
    assert not any("#t=" in x["texto"] for x in negocio.leer(N)["chat"]) and any("Enlace personal" in x["texto"] for x in negocio.leer(N)["chat"])
    r = c.get("/api/panel", headers={"x-panel-token": tok})
    assert r.status_code == 200 and r.json()["modo"] == "dueno" and r.json()["perfil"]["nombre"] == "Café Don Pepe"
    assert "51900000001" not in r.text
    # token alterado o ajeno -> 401
    assert c.get("/api/panel", headers={"x-panel-token": tok[:-2] + "xx"}).status_code == 401
    assert acceso.leer_token(tok.split(".")[0] + ".abc") is None
    # el token NO da acceso a la vista de todas las tiendas
    assert c.get("/api/tiendas", headers={"x-panel-token": tok}).status_code == 401


def test_panel_nuevo_revoca_el_enlace_anterior_y_entrega_otro(tienda_cafe, chat, enviados, cliente_webhook):
    c = cliente_webhook
    enviados.clear()
    chat.texto("panel")
    tok = enviados[-1][1].split("#t=")[1].split()[0]
    chat.texto("panel nuevo")
    tok2 = enviados[-1][1].split("#t=")[1].split()[0]
    panel_api._cache.clear()  # el panel cachea 1,5 s; la revocación se nota como mucho a los 1,5 s
    assert c.get("/api/panel", headers={"x-panel-token": tok}).status_code == 401
    assert c.get("/api/panel", headers={"x-panel-token": tok2}).status_code == 200


def test_token_vencido_no_es_valido():
    # token vencido
    venc = acceso.crear_token(N, 1, dias=-1)
    assert acceso.leer_token(venc) is None


def test_vista_de_todas_las_tiendas_solo_para_el_equipo_y_marca_simuladas(tienda_simulada, cliente_webhook):
    # 8) Vista de todas las tiendas (solo equipo) y datos simulados marcados
    c = cliente_webhook
    assert c.get("/api/tiendas").status_code == 401
    r = c.get("/api/tiendas", headers=CABECERA_ADMIN)
    t = r.json()
    assert t["totales"]["tiendas"] == 2 and t["totales"]["simuladas"] == 1, t["totales"]
    assert all("51900000001" not in str(f) and "51911111111" not in str(f) for f in t["tiendas"]), "teléfono expuesto"
    sim = [f for f in t["tiendas"] if f["simulada"]][0]
    rr = c.get("/api/panel?tienda=" + sim["id"], headers=CABECERA_ADMIN)
    assert rr.json()["perfil"]["nombre"] == "Bodega Doña Rosa" and rr.json()["simulada"]
    assert c.get("/api/panel?tienda=inexistente", headers=CABECERA_ADMIN).status_code == 404


def test_reiniciar_pide_confirmacion_y_cancelar_no_borra(tienda_con_venta, chat, enviados):
    # 9) /reiniciar pide confirmación; cancelar no borra; confirmar sí
    enviados.clear()
    chat.texto("/reiniciar")
    assert enviados[-1][0] == "botones" and [b[0] for b in enviados[-1][2]] == ["reiniciar:si", "reiniciar:no"]
    assert negocio.leer(N)["movimientos"]
    chat.boton("reiniciar:no")
    assert "no borré" in enviados[-1][1] and negocio.leer(N)["movimientos"]
    assert negocio.leer(N)["pendiente_reinicio"] is None  # cancelar limpia el pedido
    chat.boton("reiniciar:si")
    assert "venció" in enviados[-1][1] and negocio.leer(N)["movimientos"] and negocio.leer(N)["perfil"]["etapa"] == "listo"


def test_reiniciar_confirmado_sin_pedido_previo_no_borra(tienda_con_venta, chat, enviados):
    chat.boton("reiniciar:si")
    assert "venció" in enviados[-1][1] and negocio.leer(N)["movimientos"]  # sin /reiniciar previo NO borra


def test_reiniciar_confirmado_borra_y_no_resucita_enlaces_revocados(tienda_con_venta, chat, enviados):
    chat.texto("panel")
    chat.texto("panel nuevo")
    enviados.clear()
    chat.texto("/reiniciar")
    assert negocio.leer(N)["pendiente_reinicio"] and negocio.leer(N)["movimientos"]
    chat.boton("reiniciar:si")
    assert enviados[-1][0] == "lista" and negocio.leer(N)["perfil"]["etapa"] == "rubro" and not negocio.leer(N)["movimientos"]
    assert negocio.leer(N)["panel_gen"] == 1  # el reinicio no resucita enlaces revocados
    assert negocio.leer(N)["pendiente_reinicio"] is None  # el reinicio consume el pedido y no lo hereda


def test_cuota_diaria_por_tienda():
    # 10) Cuota diaria por tienda
    e0 = negocio.estado_inicial()
    ok = [negocio.usar_cuota(e0, 3) for _ in range(5)]
    assert ok == [True, True, True, False, False]


def test_registro_abierto_solo_si_esta_activado_y_con_tope(tienda_simulada, chat, enviados, monkeypatch):
    # 11) Registro abierto: otro número se registra solo si está activado, y con tope
    enviados.clear()
    chat.post_de("51922222222", type="text", text={"body": "Hola"})
    assert not enviados and negocio.leer("51922222222") is None  # cerrado por defecto
    monkeypatch.setenv("REGISTRO_ABIERTO", "1")
    monkeypatch.setenv("MAX_TIENDAS", "3")
    negocio._cache_conteo["ts"] = 0
    chat.post_de("51922222222", type="text", text={"body": "Hola"})
    assert enviados and enviados[-1][0] == "lista" and negocio.leer("51922222222") is not None
    negocio._cache_conteo["ts"] = 0
    enviados.clear()
    chat.post_de("51933333333", type="text", text={"body": "Hola"})
    assert not enviados, "debe respetar el tope de tiendas"
    chat.post_de("51922222222", type="text", text={"body": "algo"})
    assert enviados  # el ya registrado sigue pudiendo escribir


@pytest.mark.parametrize(
    "url",
    ["", "http://frontend.example.invalid", "https://example.invalid/#otro"]
)
def test_panel_no_revoca_si_url_invalida(
    tienda_cafe, chat, enviados, monkeypatch, url
):
    monkeypatch.setenv("PANEL_PUBLIC_URL", url)
    anterior = negocio.leer(N)["panel_gen"]

    chat.texto("panel nuevo")

    assert negocio.leer(N)["panel_gen"] == anterior
    assert "#t=" not in enviados[-1][1]
