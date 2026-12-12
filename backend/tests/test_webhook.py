"""Pruebas del flujo de WhatsApp: alta de tienda, registro de ventas, boletas, panel y reinicio.

Se ejecuta como script, sin red ni Gemini real (todo se simula):
    py tests/test_webhook.py      (desde backend/)
"""
import os, json, hmac, hashlib, tempfile, sys, types as T
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.update(WHATSAPP_VERIFY_TOKEN="tok-test", META_APP_SECRET="secreto-test", WHATSAPP_ALLOWED_NUMBERS="51900000001",
                  GEMMYPE_DATA=tempfile.mkdtemp()+"/estado.json", GEMINI_API_KEY="x", PANEL_CLAVE="clave-panel-de-prueba-123", PANEL_SECRETO="secreto-de-panel-muy-largo-123456", PUBLIC_URL="https://demo.example.run.app", CUOTA_DIA="40")
from fastapi.testclient import TestClient
import main, whatsapp, negocio, panel_api, agente

env = []
async def ft(a, t): env.append(("texto", t)); return True
async def fb(a, p, o): env.append(("botones", p, o)); return True
async def fl(a, c, b, f): env.append(("lista", c, f)); return True
whatsapp.enviar_texto, whatsapp.enviar_botones, whatsapp.enviar_lista = ft, fb, fl

resp = []
async def fake_gemini(texto, catalogo, fiados, media=None, perfil=None):
    fake_gemini.perfil = perfil
    return resp.pop(0)
app = main.FastAPI()
app.include_router(whatsapp.crear_router(fake_gemini))
app.get("/api/panel")(panel_api.panel); app.get("/api/tiendas")(panel_api.tiendas)
c = TestClient(app)
N = "51900000001"; n_id = [0]
def post(**msg):
    n_id[0] += 1
    msg.setdefault("id", f"m{n_id[0]}"); msg["from"] = N
    cuerpo = json.dumps({"entry":[{"changes":[{"value":{"messages":[msg]}}]}]}).encode()
    h = {"x-hub-signature-256": "sha256="+hmac.new(b"secreto-test", cuerpo, hashlib.sha256).hexdigest()}
    assert c.post("/webhook/whatsapp", content=cuerpo, headers=h).status_code == 200
def texto(t): post(type="text", text={"body": t})
def lista(i): post(type="interactive", interactive={"list_reply": {"id": i, "title": "x"}})
def boton(i): post(type="interactive", interactive={"button_reply": {"id": i, "title": "x"}})

# 1) Onboarding: saludo -> lista de rubros
texto("Hola")
assert env[-1][0] == "lista" and len(env[-1][2]) == 6, env[-1]
# texto libre en etapa rubro se entiende por palabra clave ("café")
lista("rubro:cafeteria")
assert "cómo se llama" in env[-1][1].lower()
est = negocio.leer(N); assert est["perfil"]["etapa"] == "nombre" and "capuchino" in est["inventario"]
# nombre del negocio
texto("Café Don Pepe")
assert "Café Don Pepe" in env[-1][1] and "capuchinos" in env[-1][1]
assert negocio.leer(N)["perfil"]["etapa"] == "listo"
# 2) Venta con rubro en el contexto de la IA
resp.append({"intencion":"venta","respuesta":"Listo","operaciones":[{"tipo":"venta","producto":"capuchino","cantidad":4}],"confirmacion":None,"boleta":None,"llamadas":[{"nombre":"registrar_venta","args":{"producto":"capuchino","cantidad":4}}],"modelo":"m","ms":10,"transcripcion":""})
texto("vendí 4 capuchinos")
assert fake_gemini.perfil["rubro_nombre"] == "Cafetería / restaurante" and fake_gemini.perfil["nombre"] == "Café Don Pepe"
assert "4 × Capuchino = S/ 36.00" in env[-1][1], env[-1]
# 3) Foto de boleta -> pregunta tipo -> el dueño elige "Gasto"
resp.append({"intencion":"otro","respuesta":"ok","operaciones":[],"confirmacion":None,"transcripcion":"BOLETA","llamadas":[],"modelo":"m","ms":10,
    "boleta":{"comercio":"Makro","total":120.5,"resumen":"Insumos","sugerencia":"compra","items":[{"producto":"cafe","cantidad":10,"costo_unit":1.5}]}})
post(type="image", image={"id":"IMG1"}) if False else None
async def fake_dl(mid): return (b"x", "image/jpeg")
whatsapp.descargar_media = fake_dl
post(type="image", image={"id":"IMG1"})
assert env[-1][0] == "botones" and "Makro" in env[-1][1] and "compra" in env[-1][1], env[-1]
assert [b[0] for b in env[-1][2]] == ["bol:compra","bol:gasto","bol:venta"]
boton("bol:compra")
assert "Compra a Makro" in env[-1][1], env[-1]
assert negocio.leer(N)["inventario"]["cafe"]["stock"] == 70
boton("bol:compra"); assert "ya no está pendiente" in env[-1][1]
# 4) Boleta como venta sin ítems del catálogo -> ingreso por el total
resp.append({"intencion":"otro","respuesta":"","operaciones":[],"confirmacion":None,"transcripcion":"","llamadas":[],"modelo":"m","ms":1,
    "boleta":{"comercio":"Café Don Pepe","total":30.0,"resumen":"2 tostadas","sugerencia":"venta","items":[]}})
post(type="image", image={"id":"IMG2"}); boton("bol:venta")
assert "Venta: 2 tostadas = S/ 30.00" in env[-1][1], env[-1]
# 5) Producto nuevo: validar() con llamadas del modelo (la venta llega ANTES que crear_producto)
C = lambda n, **a: T.SimpleNamespace(name=n, args=a)
v = agente.validar([C("registrar_venta", producto="flat_white", cantidad=2), C("crear_producto", nombre="Flat White", unidad="taza", precio_venta=11, costo=3),
                  C("responder", mensaje="ok", intencion="venta", transcripcion="")], {"cafe": {}})
assert [o["tipo"] for o in v["operaciones"]] == ["producto_nuevo", "venta"] and v["operaciones"][0]["producto"] == "flat_white", v
e = negocio.estado_inicial("otro"); lin, al = negocio.aplicar_ops(e, v["operaciones"], "texto")
assert e["inventario"]["flat_white"]["stock"] == 0 and not al and any("Flat White" in l for l in lin), (lin, al)
# boleta inválida (sin total) se descarta
v = agente.validar([C("consultar_tipo_boleta", comercio="X", total=0, sugerencia="compra")], {})
assert v["boleta"] is None and v["descartadas"]
# 6) Panel en vivo
assert c.get("/api/panel").status_code == 401
assert c.get("/api/panel", headers={"x-panel-clave": "mala"}).status_code == 401
r = c.get("/api/panel", headers={"x-panel-clave": "clave-panel-de-prueba-123"}); d = r.json()
assert r.status_code == 200 and d["perfil"]["nombre"] == "Café Don Pepe" and d["telefono"].startswith("+51 9") and N not in json.dumps(d), d.get("telefono")
assert len(d["chat"]) >= 6 and d["chat"][-1]["rol"] == "bot" and d["traza"] and "vistos" not in d
# 7) Enlace personal al panel (token firmado)
import acceso
env.clear(); texto("panel")
msg = env[-1][1]; assert "https://demo.example.run.app/panel.html#t=" in msg, msg
tok = msg.split("#t=")[1].split()[0]
d = acceso.leer_token(tok); assert d and d["n"] == N and d["g"] == 0, d
# el espejo del panel NO contiene el enlace
assert not any("#t=" in x["texto"] for x in negocio.leer(N)["chat"]) and any("Enlace personal" in x["texto"] for x in negocio.leer(N)["chat"])
r = c.get("/api/panel", headers={"x-panel-token": tok}); assert r.status_code == 200 and r.json()["modo"] == "dueno" and r.json()["perfil"]["nombre"] == "Café Don Pepe"
assert "51900000001" not in r.text
# token alterado o ajeno -> 401
assert c.get("/api/panel", headers={"x-panel-token": tok[:-2] + "xx"}).status_code == 401
assert acceso.leer_token(tok.split(".")[0] + ".abc") is None
# el token NO da acceso a la vista de todas las tiendas
assert c.get("/api/tiendas", headers={"x-panel-token": tok}).status_code == 401
# «panel nuevo» revoca el anterior y entrega otro
texto("panel nuevo"); tok2 = env[-1][1].split("#t=")[1].split()[0]
panel_api._cache.clear()  # el panel cachea 1,5 s; la revocación se nota como mucho a los 1,5 s
assert c.get("/api/panel", headers={"x-panel-token": tok}).status_code == 401
assert c.get("/api/panel", headers={"x-panel-token": tok2}).status_code == 200
# token vencido
import time as _t
venc = acceso.crear_token(N, 1, dias=-1); assert acceso.leer_token(venc) is None
# 8) Vista de todas las tiendas (solo equipo) y datos simulados marcados
negocio.transaccion("51911111111", lambda e: (negocio.aplicar_rubro(e, "bodega"), e["perfil"].update(nombre="Bodega Doña Rosa", etapa="listo"), e.__setitem__("demo", True)))
panel_api._cache.clear()
assert c.get("/api/tiendas").status_code == 401
r = c.get("/api/tiendas", headers={"x-panel-clave": "clave-panel-de-prueba-123"}); t = r.json()
assert t["totales"]["tiendas"] == 2 and t["totales"]["simuladas"] == 1, t["totales"]
assert all("51900000001" not in str(f) and "51911111111" not in str(f) for f in t["tiendas"]), "teléfono expuesto"
sim = [f for f in t["tiendas"] if f["simulada"]][0]
rr = c.get("/api/panel?tienda=" + sim["id"], headers={"x-panel-clave": "clave-panel-de-prueba-123"}); assert rr.json()["perfil"]["nombre"] == "Bodega Doña Rosa" and rr.json()["simulada"]
assert c.get("/api/panel?tienda=inexistente", headers={"x-panel-clave": "clave-panel-de-prueba-123"}).status_code == 404
# 9) /reiniciar pide confirmación; cancelar no borra; confirmar sí
env.clear(); texto("/reiniciar"); assert env[-1][0] == "botones" and [b[0] for b in env[-1][2]] == ["reiniciar:si", "reiniciar:no"]
assert negocio.leer(N)["movimientos"]
boton("reiniciar:no"); assert "no borré" in env[-1][1] and negocio.leer(N)["movimientos"]
assert negocio.leer(N)["pendiente_reinicio"] is None  # cancelar limpia el pedido
boton("reiniciar:si"); assert "venció" in env[-1][1] and negocio.leer(N)["movimientos"]  # sin /reiniciar previo NO borra
texto("/reiniciar"); assert negocio.leer(N)["pendiente_reinicio"]
boton("reiniciar:si"); assert env[-1][0] == "lista" and negocio.leer(N)["perfil"]["etapa"] == "rubro" and not negocio.leer(N)["movimientos"]
assert negocio.leer(N)["panel_gen"] == 1  # el reinicio no resucita enlaces revocados
assert negocio.leer(N)["pendiente_reinicio"] is None  # el reinicio consume el pedido y no lo hereda
# 10) Cuota diaria por tienda
e0 = negocio.estado_inicial(); ok = [negocio.usar_cuota(e0, 3) for _ in range(5)]; assert ok == [True, True, True, False, False]
# 11) Registro abierto: otro número se registra solo si está activado, y con tope
def post_de(num, **msg):
    n_id[0] += 1; msg.setdefault("id", f"x{n_id[0]}"); msg["from"] = num
    cuerpo = json.dumps({"entry":[{"changes":[{"value":{"messages":[msg]}}]}]}).encode()
    h = {"x-hub-signature-256": "sha256="+hmac.new(b"secreto-test", cuerpo, hashlib.sha256).hexdigest()}
    assert c.post("/webhook/whatsapp", content=cuerpo, headers=h).status_code == 200
env.clear(); post_de("51922222222", type="text", text={"body": "Hola"}); assert not env and negocio.leer("51922222222") is None  # cerrado por defecto
os.environ["REGISTRO_ABIERTO"] = "1"; os.environ["MAX_TIENDAS"] = "3"; negocio._cache_conteo["ts"] = 0
post_de("51922222222", type="text", text={"body": "Hola"}); assert env and env[-1][0] == "lista" and negocio.leer("51922222222") is not None
negocio._cache_conteo["ts"] = 0; env.clear()
post_de("51933333333", type="text", text={"body": "Hola"}); assert not env, "debe respetar el tope de tiendas"
post_de("51922222222", type="text", text={"body": "algo"}); assert env  # el ya registrado sigue pudiendo escribir
del os.environ["REGISTRO_ABIERTO"]
print("TODO OK")
