"""Pruebas de seguridad: cabeceras, límites de intentos, enlaces de dueño, reinicio y CSP.

Se ejecuta como script, sin red:
    py tests/test_seguridad.py    (desde backend/)
"""
import os, json, hmac, hashlib, tempfile, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.update(WHATSAPP_VERIFY_TOKEN="tok-test", META_APP_SECRET="secreto-test", WHATSAPP_ALLOWED_NUMBERS="51900000001",
                  GEMMYPE_DATA=tempfile.mkdtemp() + "/estado.json", GEMINI_API_KEY="x", PANEL_CLAVE="clave-panel-de-prueba-123",
                  PANEL_SECRETO="secreto-de-panel-muy-largo-123456", PUBLIC_URL="https://demo.example.run.app", CUOTA_DIA="40")
os.environ.pop("ENABLE_DEMO_API", None)
from fastapi.testclient import TestClient
import main, whatsapp, negocio, acceso, panel_api

env = []
async def ft(a, t): env.append(("texto", t)); return True
async def fb(a, p, o): env.append(("botones", p, o)); return True
async def fl(a, c, b, f): env.append(("lista", c, f)); return True
whatsapp.enviar_texto, whatsapp.enviar_botones, whatsapp.enviar_lista = ft, fb, fl
c = TestClient(main.app)  # app real: middleware + frontend montado
OK = {"x-panel-clave": "clave-panel-de-prueba-123"}

# --- 1) Cabeceras con texto no ASCII -> 401/403, nunca 500 (TestClient relanza las excepciones del servidor)
assert c.get("/api/panel", headers={"x-panel-clave": "contraseña-ñ".encode("utf-8")}).status_code == 401
assert c.get("/api/panel", headers={"x-panel-token": "ñandú.firmañ".encode("utf-8")}).status_code == 401
assert c.get("/api/tiendas", headers={"x-panel-clave": "ñ".encode("utf-8")}).status_code == 401
assert acceso.leer_token("ñandú.firmañ") is None and acceso.leer_token("abc.ñ") is None
assert c.post("/webhook/whatsapp", content=b"{}", headers={"x-hub-signature-256": "sha256=ñ".encode("utf-8")}).status_code == 403
assert c.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "ñ", "hub.challenge": "1"}).status_code == 403
assert c.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "tok-test", "hub.challenge": "42"}).text == "42"
assert c.get("/api/panel?tienda=ñandú", headers=OK).status_code == 404  # compare_digest de la tienda con texto no ASCII

# --- 2) Límite por IP: 25 fallos de A -> 429; B con la clave correcta -> 200; A con la clave correcta también (un acierto nunca se bloquea)
panel_api._fallos_ip.clear(); panel_api._fallos_global.clear()
A, B = {"x-forwarded-for": "203.0.113.7, 10.0.0.1"}, {"x-forwarded-for": "198.51.100.9"}
cods = [c.get("/api/panel", headers={**A, "x-panel-clave": "mala"}).status_code for _ in range(25)]
assert cods[:20] == [401] * 20 and cods[20:] == [429] * 5, cods
assert c.get("/api/panel", headers={**B, **OK}).status_code == 200
assert c.get("/api/panel", headers={**A, **OK}).status_code == 200
assert c.get("/api/panel", headers={**B, "x-panel-clave": "mala"}).status_code == 401  # B no heredó los fallos de A
# otra IP sin X-Forwarded-For (request.client.host) cuenta aparte
assert c.get("/api/panel", headers={"x-panel-clave": "mala"}).status_code == 401
# la ventana es de 60 s: envejecer las entradas libera la IP
for q in panel_api._fallos_ip.values(): q.clear()
panel_api._fallos_global.clear()
assert c.get("/api/panel", headers={**A, "x-panel-clave": "mala"}).status_code == 401
# techo global (300/min) solo para fallos, y la memoria no crece sin límite
panel_api._fallos_ip.clear(); panel_api._fallos_global.clear()
for i in range(300):
    assert c.get("/api/panel", headers={"x-forwarded-for": f"10.1.{i // 250}.{i % 250}", "x-panel-clave": "mala"}).status_code == 401
assert c.get("/api/panel", headers={"x-forwarded-for": "10.9.9.9", "x-panel-clave": "mala"}).status_code == 429
assert c.get("/api/panel", headers={"x-forwarded-for": "10.9.9.9", **OK}).status_code == 200  # el acierto pasa aunque el techo global esté lleno
assert len(panel_api._fallos_ip) <= 301, len(panel_api._fallos_ip)
# las entradas viejas se limpian: con todo vencido, un fallo nuevo deja solo su propia IP
for q in panel_api._fallos_ip.values(): q.clear()
panel_api._fallos_global.clear()
c.get("/api/panel", headers={"x-forwarded-for": "10.7.7.7", "x-panel-clave": "mala"})
assert list(panel_api._fallos_ip) == ["10.7.7.7"], list(panel_api._fallos_ip)
panel_api._fallos_ip.clear(); panel_api._fallos_global.clear()

# --- 3) Webhook: /reiniciar y onboarding
N = "51900000001"; n_id = [0]
def post(**msg):
    n_id[0] += 1; msg.setdefault("id", f"s{n_id[0]}"); msg["from"] = N
    cuerpo = json.dumps({"entry": [{"changes": [{"value": {"messages": [msg]}}]}]}).encode()
    h = {"x-hub-signature-256": "sha256=" + hmac.new(b"secreto-test", cuerpo, hashlib.sha256).hexdigest()}
    assert c.post("/webhook/whatsapp", content=cuerpo, headers=h).status_code == 200
texto = lambda t: post(type="text", text={"body": t})
lista = lambda i: post(type="interactive", interactive={"list_reply": {"id": i, "title": "x"}})
boton = lambda i: post(type="interactive", interactive={"button_reply": {"id": i, "title": "x"}})

texto("Hola"); lista("rubro:cafeteria")
texto("Se llama CoffePe")
assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe" and negocio.leer(N)["perfil"]["etapa"] == "listo", negocio.leer(N)["perfil"]
assert "*CoffePe*" in env[-1][1], env[-1]
# prefijo solo / vacío: pide el nombre otra vez y sigue en la etapa «nombre»
boton("reiniciar:si")  # sin /reiniciar previo: NO borra
assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe" and "venció" in env[-1][1], env[-1]
texto("/reiniciar"); assert negocio.leer(N)["pendiente_reinicio"]
# pedido vencido (>5 min): no borra y se consume
negocio.transaccion(N, lambda e: e.__setitem__("pendiente_reinicio", int(time.time() * 1000) - 6 * 60 * 1000))
boton("reiniciar:si")
assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe" and "venció" in env[-1][1] and negocio.leer(N)["pendiente_reinicio"] is None
# pedido a 4 min: sí borra; luego no hereda el campo y un segundo «sí» ya no borra
texto("/reiniciar")
negocio.transaccion(N, lambda e: e.__setitem__("pendiente_reinicio", int(time.time() * 1000) - 4 * 60 * 1000))
boton("reiniciar:si")
est = negocio.leer(N); assert est["perfil"]["etapa"] == "rubro" and est["pendiente_reinicio"] is None, est["perfil"]
lista("rubro:bodega"); texto("«Mi negocio es Bodega Doña Rosa».")
assert negocio.leer(N)["perfil"]["nombre"] == "Bodega Doña Rosa", negocio.leer(N)["perfil"]
# estados guardados sin el campo no rompen
assert negocio.normalizar({"perfil": {}})["pendiente_reinicio"] is None and negocio.estado_inicial()["pendiente_reinicio"] is None
# limpieza del nombre
L = whatsapp.limpiar_nombre
assert L("Se llama CoffePe") == "CoffePe" and L("SE LLAMÁ  Café Don Pepe.") == "Café Don Pepe" and L("Nombre: Ñandú") == "Ñandú"
assert L("El nombre es \"Panadería X\"") == "Panadería X" and L("somos Los Tres") == "Los Tres" and L("es Mype") == "Mype"
assert L("Espresso Bar") == "Espresso Bar" and L("Bodega S.A.") == "Bodega S.A." and L("Éste es") == "Éste es"
assert L("Se llama") == "" and L("   ") == "" and L("es.") == "" and len(L("x" * 200)) == 60
negocio.transaccion("51900000001", lambda e: negocio.aplicar_rubro(e, "otro"))
texto("se llama"); assert negocio.leer(N)["perfil"]["etapa"] == "nombre" and "No logré leer" in env[-1][1], env[-1]
texto("Se llama CoffePe"); assert negocio.leer(N)["perfil"]["nombre"] == "CoffePe"

# --- 4) /api/mensaje falla cerrado
assert "ENABLE_DEMO_API" not in os.environ
assert c.post("/api/mensaje", data={"texto": "hola", "contexto": "{}"}).status_code == 404
os.environ["ENABLE_DEMO_API"] = "0"; assert c.post("/api/mensaje", data={"texto": "hola"}).status_code == 404
os.environ["ENABLE_DEMO_API"] = "1"; assert c.post("/api/mensaje", data={"texto": "x" * 2000}).status_code == 413  # habilitado: llega a la validación
del os.environ["ENABLE_DEMO_API"]
assert c.post("/api/mensaje", data={"texto": "hola"}).status_code == 404

# --- 5) Cabeceras de seguridad
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
for ruta in ("/panel.html", "/panel.js", "/Panel.html", "/./panel.html"):
    r = c.get(ruta)
    assert r.headers.get("content-security-policy") == CSP, (ruta, r.status_code, dict(r.headers))
for ruta in ("/privacidad.html", "/", "/index.html", "/api/salud", "/api/panel", "/webhook/whatsapp"):
    r = c.get(ruta)
    assert "content-security-policy" not in r.headers, ruta
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["referrer-policy"] == "no-referrer" and r.headers["x-frame-options"] == "DENY", (ruta, dict(r.headers))
assert c.get("/api/salud").json()["ok"] is True and c.get("/api/panel", headers=OK).json() is not None  # el JSON no se rompe
assert c.get("/panel.html").status_code == 200

# --- 6) Tope de tiendas más preciso: la caché de contar() se invalida al crear una tienda
os.environ["REGISTRO_ABIERTO"] = "1"; os.environ["MAX_TIENDAS"] = "4"
negocio._cache_conteo.update(ts=0.0, n=0); n0 = negocio.contar(); assert negocio._cache_conteo["ts"] > 0
negocio.transaccion("51966666666", lambda e: None); assert negocio._cache_conteo["ts"] == 0.0 and negocio.contar() == n0 + 1
negocio.transaccion("51966666666", lambda e: None); assert negocio._cache_conteo["ts"] > 0  # una tienda existente no invalida
del os.environ["REGISTRO_ABIERTO"]
print("TODO OK (seguridad)")
