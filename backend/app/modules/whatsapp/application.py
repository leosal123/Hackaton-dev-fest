"""
GemMype · Webhook de WhatsApp Cloud API (Meta)

  GET  /webhook/whatsapp   verificación inicial del webhook (hub.challenge)
  POST /webhook/whatsapp   mensajes entrantes (texto, imagen, audio, botón de confirmación)

Seguridad:
  - Se verifica la firma X-Hub-Signature-256 (HMAC-SHA256 con META_APP_SECRET) sobre el cuerpo crudo.
  - Solo atiende a números de dueños en WHATSAPP_ALLOWED_NUMBERS.
  - Descarga de medios restringida a hosts de Meta y con tope de tamaño.
  - Mensajes duplicados (Meta reintenta) se ignoran por message id.
  - Los secretos se leen del entorno; nunca se registran en logs.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re
import time
import unicodedata
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse
from uuid import uuid4

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import SecretStr, ValidationError

from app import config
from app.modules.acceso import application as acceso
from app.modules.agentes.application import Seguimiento
from app.modules.cola import application as cola
from app.modules.mcp import application as mcp_app
from app.modules.negocio import application as negocio
from app.modules.whatsapp.boletas import discrepancia_boleta

log = logging.getLogger("gemmype.wa")

VERSION = config.ajustes().whatsapp_api_version
GRAPH = f"https://graph.facebook.com/{VERSION}"
MAX_MEDIA = 6 * 1024 * 1024
HOSTS_MEDIA = ("fbsbx.com", "facebook.com", "fbcdn.net", "whatsapp.net", "whatsapp.com")
MIME_OK = {"image/jpeg", "image/png", "image/webp", "audio/ogg", "audio/mpeg", "audio/mp4", "audio/aac", "audio/amr"}

Consultar = Callable[..., Awaitable[dict[str, Any]]]


def _env(nombre: str) -> str:
    valor = getattr(config.ajustes(), nombre.lower())
    return (valor.get_secret_value() if isinstance(valor, SecretStr) else valor).strip()


def _permitidos() -> set[str]:
    return {n.strip().lstrip("+") for n in _env("WHATSAPP_ALLOWED_NUMBERS").split(",") if n.strip()}


def _entero_env(nombre: str, defecto: int) -> int:
    try:
        return max(1, int(_env(nombre) or defecto))
    except ValueError:
        return defecto


def _autorizado(numero: str) -> bool:
    """Lista cerrada (demo) o registro abierto con tope de tiendas (REGISTRO_ABIERTO=1)."""
    if numero in _permitidos():
        return True
    if _env("REGISTRO_ABIERTO") != "1" or not numero.isdigit() or len(numero) > 15:
        return False
    if negocio.leer(numero) is not None:
        return True
    return negocio.contar() < _entero_env("MAX_TIENDAS", 50)


def firma_valida(cuerpo: bytes, cabecera: str | None) -> bool:
    secreto = _env("META_APP_SECRET")
    if not secreto or not cabecera or not cabecera.startswith("sha256="):
        return False
    esperado = hmac.new(secreto.encode(), cuerpo, hashlib.sha256).hexdigest()
    # Se comparan bytes: con str, compare_digest lanza TypeError si hay texto no ASCII (→ 500).
    return hmac.compare_digest(esperado.encode(), cabecera.removeprefix("sha256=").encode())


# Límite simple por número (en memoria): 20 mensajes por minuto
_ventana: dict[str, deque[float]] = defaultdict(deque)


def _excede_limite(numero: str) -> bool:
    ahora, q = time.monotonic(), _ventana[numero]
    while q and ahora - q[0] > 60:
        q.popleft()
    if len(q) >= 20:
        return True
    q.append(ahora)
    return False


# ---------------------------------------------------------------------------
# Cliente de la Graph API
# ---------------------------------------------------------------------------
def _auth() -> dict[str, str]:
    return {"Authorization": f"Bearer {_env('WHATSAPP_ACCESS_TOKEN')}"}


async def enviar(a: str, cuerpo: dict[str, Any]) -> bool:
    """True si Meta aceptó el mensaje. El panel usa esto para no mostrar como entregado lo que no llegó."""
    pid = _env("WHATSAPP_PHONE_NUMBER_ID")
    if not pid or not _env("WHATSAPP_ACCESS_TOKEN"):
        log.error("Faltan WHATSAPP_PHONE_NUMBER_ID / WHATSAPP_ACCESS_TOKEN: no se puede responder.")
        return False
    payload = {"messaging_product": "whatsapp", "to": a, **cuerpo}
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(f"{GRAPH}/{pid}/messages", headers=_auth(), json=payload)
    if r.status_code >= 400:
        # El error de Meta no contiene secretos; se registra el código y el mensaje.
        log.error("Meta rechazó el envío (%s): %s", r.status_code, r.text[:300])
    return r.status_code < 400


async def enviar_texto(a: str, texto: str) -> bool:
    return await enviar(a, {"type": "text", "text": {"body": texto[:4000], "preview_url": False}})


async def enviar_botones(a: str, pregunta: str, opciones: list[tuple[str, str]]) -> bool:
    """Botones de respuesta rápida (máx. 3, título ≤ 20 caracteres)."""
    botones = [{"type": "reply", "reply": {"id": i, "title": t[:20]}} for i, t in opciones[:3]]
    return await enviar(a, {"type": "interactive", "interactive": {
        "type": "button", "body": {"text": pregunta[:1000]}, "action": {"buttons": botones}}})


async def enviar_lista(a: str, cuerpo: str, boton: str, filas: list[tuple[str, str]]) -> bool:
    """Lista desplegable (hasta 10 opciones, título ≤ 24 caracteres)."""
    rows = [{"id": i, "title": t[:24]} for i, t in filas[:10]]
    return await enviar(a, {"type": "interactive", "interactive": {
        "type": "list", "body": {"text": cuerpo[:1000]},
        "action": {"button": boton[:20], "sections": [{"title": "Rubros", "rows": rows}]}}})


async def descargar_media(media_id: str) -> tuple[bytes, str]:
    """1) GET /{media_id} -> url temporal  2) GET url con el mismo token -> bytes."""
    async with httpx.AsyncClient(timeout=30, follow_redirects=False) as c:
        meta = await c.get(f"{GRAPH}/{media_id}", headers=_auth())
        meta.raise_for_status()
        info = meta.json()
        url, mime = info.get("url", ""), (info.get("mime_type") or "").split(";")[0].lower()
        host = urlparse(url).hostname or ""
        if urlparse(url).scheme != "https" or not any(host == h or host.endswith("." + h) for h in HOSTS_MEDIA):
            raise ValueError("URL de medio no confiable")
        if mime not in MIME_OK:
            raise ValueError(f"Tipo de medio no soportado: {mime}")
        if int(info.get("file_size") or 0) > MAX_MEDIA:
            raise ValueError("Archivo demasiado grande")
        datos = bytearray()
        async with c.stream("GET", url, headers=_auth()) as r:
            r.raise_for_status()
            async for trozo in r.aiter_bytes():
                datos.extend(trozo)
                if len(datos) > MAX_MEDIA:
                    raise ValueError("Archivo demasiado grande")
    return bytes(datos), mime


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
def crear_router(consultar: Consultar) -> APIRouter:
    router = APIRouter()

    @router.get("/webhook/whatsapp")
    def verificar(
        modo: str = Query("", alias="hub.mode"),
        token: str = Query("", alias="hub.verify_token"),
        reto: str = Query("", alias="hub.challenge"),
    ) -> PlainTextResponse:
        esperado = _env("WHATSAPP_VERIFY_TOKEN")
        if modo == "subscribe" and esperado and hmac.compare_digest(token.encode(), esperado.encode()):
            return PlainTextResponse(reto)
        raise HTTPException(403, "Verificación rechazada")

    @router.post("/webhook/whatsapp")
    async def recibir(request: Request, fondo: BackgroundTasks) -> dict[str, bool]:
        cuerpo = await request.body()
        if len(cuerpo) > 1_000_000:
            raise HTTPException(413, "Cuerpo demasiado grande")
        if not firma_valida(cuerpo, request.headers.get("x-hub-signature-256")):
            raise HTTPException(403, "Firma inválida")
        try:
            data = json.loads(cuerpo)
        except ValueError:
            raise HTTPException(400, "JSON inválido")
        try:
            tareas = [cola.MensajeTarea(mensaje=m) for entrada in data.get("entry", [])
                      for cambio in entrada.get("changes", []) for m in (cambio.get("value") or {}).get("messages", [])]
        except (AttributeError, TypeError, ValidationError):
            raise HTTPException(400, "Estructura del mensaje invalida") from None
        if not tareas:
            return {"ok": True}

        async def procesar_local(mensaje: dict[str, Any]) -> None:
            await procesar(mensaje, consultar)

        if any(len(tarea.model_dump_json().encode()) > 1_000_000 for tarea in tareas):
            raise HTTPException(413, "Tarea demasiado grande")

        try:
            adaptador = cola.crear_cola(fondo, procesar_local)
            for tarea in tareas:
                await adaptador.encolar(tarea)
        except Exception:
            log.error("No se pudo encolar el lote de WhatsApp")
            raise HTTPException(503, "Cola no disponible") from None
        return {"ok": True}

    @router.post("/internal/tareas/procesar", include_in_schema=False)
    async def worker(request: Request) -> dict[str, bool]:
        await cola.validar_worker(request.headers.get("authorization", ""))
        cuerpo = await request.body()
        if len(cuerpo) > 1_000_000:
            raise HTTPException(413, "Cuerpo demasiado grande")
        try:
            tarea = cola.MensajeTarea.model_validate_json(cuerpo)
        except ValidationError:
            raise HTTPException(400, "Tarea invalida") from None
        try:
            await procesar(tarea.mensaje, consultar, reintentar=True)
        except Exception:
            raise HTTPException(503, "Procesamiento interrumpido") from None
        return {"ok": True}

    return router


EJEMPLOS = {
    "bodega": "«Vendí 3 cajas de leche y fié 2 aceites a la señora María»",
    "cafeteria": "«Vendí 4 capuchinos y 2 tostadas de salmón» o una foto de tu boleta",
    "ferreteria": "«Vendí 5 bolsas de cemento y 2 galones de pintura»",
    "botica": "«Vendí 3 paracetamol y 1 alcohol»",
    "ropa": "«Vendí 2 polos y 1 jean»",
    "otro": "«Vendí 3 unidades de lo que sea» (yo voy creando tus productos)",
}
PALABRAS_RUBRO = {
    "bodega": ("bodega", "minimarket", "abarrote", "tienda"),
    "cafeteria": ("caf", "restaur", "comida", "menu", "menú", "cevich", "pollería", "polleria"),
    "ferreteria": ("ferret", "construcc"),
    "botica": ("botica", "farmac"),
    "ropa": ("ropa", "boutique", "moda", "zapat"),
    "otro": ("otro",),
}


def _rubro_por_texto(texto: str) -> str | None:
    t = texto.lower()
    for clave, palabras in PALABRAS_RUBRO.items():
        if any(p in t for p in palabras):
            return clave
    return None


# ---------------------------------------------------------------------------
# Salida con espejo en el panel en vivo
# ---------------------------------------------------------------------------
AVISO_NO_ENTREGADO = "\n⚠️ No se pudo entregar por WhatsApp"


async def _decir(numero: str, texto: str, visible: str | None = None) -> None:
    """Envía por WhatsApp y deja el espejo en el panel. `visible` evita copiar al panel datos sensibles (enlaces)."""
    ok = await enviar_texto(numero, texto)
    espejo = texto if visible is None else visible
    negocio.transaccion(numero, lambda e: negocio.log_chat(e, "bot", espejo + ("" if ok else AVISO_NO_ENTREGADO)))


async def _decir_botones(numero: str, pregunta: str, opciones: list[tuple[str, str]]) -> bool:
    ok = await enviar_botones(numero, pregunta, opciones)
    negocio.transaccion(numero, lambda e: negocio.log_chat(
        e, "bot", pregunta + "\n" + " · ".join(f"[{t}]" for _, t in opciones) + ("" if ok else AVISO_NO_ENTREGADO)))
    return ok


def _log_entrada(numero: str, tipo: str, texto: str) -> None:
    negocio.transaccion(numero, lambda e: negocio.log_chat(e, "dueno", texto, tipo))


# ---------------------------------------------------------------------------
# Onboarding: rubro y nombre del negocio antes de registrar nada
# ---------------------------------------------------------------------------
async def _pedir_rubro(numero: str, reintento: bool = False) -> None:
    cuerpo = ("Elige una opción de la lista 👇" if reintento else
              "¡Hola! Soy *GemMype*, tu administrador silencioso 🤖\n\nPara entender tus boletas, audios y fotos, "
              "primero cuéntame: ¿a qué rubro se dedica tu negocio?")
    ok = await enviar_lista(numero, cuerpo, "Elegir rubro", [(f"rubro:{k}", n) for k, n in negocio.RUBROS])
    negocio.transaccion(numero, lambda e: negocio.log_chat(e, "bot", cuerpo + "\n[Lista de rubros]" + ("" if ok else AVISO_NO_ENTREGADO)))


# Prefijos con los que la gente responde «¿cómo se llama tu negocio?» (se comparan sin mayúsculas ni tildes).
_PREFIJO_NOMBRE = re.compile(
    r"nombre\s*:|(?:mi\s+(?:negocio|tienda|local)\s+(?:se\s+llama|es)|el\s+nombre\s+es|se\s+llama|somos|es)(?![a-z0-9])")
_COMILLAS = " \t\"'“”„«»‘’`"


def _sin_tildes(texto: str) -> str:
    """Minúsculas y sin tildes, con el MISMO largo que el original (para cortar el original por índice)."""
    return "".join(unicodedata.normalize("NFD", c)[0].lower() for c in unicodedata.normalize("NFC", texto))


def limpiar_nombre(texto: str) -> str:
    """«Se llama CoffePe.» -> «CoffePe». Quita el prefijo de cortesía, comillas y punto final; máx. 60 caracteres."""
    t = unicodedata.normalize("NFC", "".join(ch for ch in texto if ch.isprintable())).strip(_COMILLAS)[:200]
    m = _PREFIJO_NOMBRE.match(_sin_tildes(t))
    if m:
        t = t[m.end():].lstrip(" \t:,-").strip(_COMILLAS)
    for _ in range(3):  # comillas y punto final, en cualquier orden («CoffePe».)
        t = t.strip(_COMILLAS)
        if t.endswith(".") and not re.search(r"(?:^|[\s.])[A-Za-z]\.$", t):  # conserva siglas como «S.A.»
            t = t[:-1]
    return t.strip(_COMILLAS)[:60].strip()


async def _onboarding(numero: str, etapa: str | None, tipo: str, texto: str, boton: str) -> None:
    if etapa == "rubro":
        clave = boton.split(":", 1)[1] if boton.startswith("rubro:") else _rubro_por_texto(texto)
        if clave in negocio.PLANTILLAS:
            _log_entrada(numero, "boton", f"Rubro: {negocio.NOMBRE_RUBRO[clave]}")
            negocio.transaccion(numero, lambda e: negocio.aplicar_rubro(e, clave))
            await _decir(numero, f"Perfecto, *{negocio.NOMBRE_RUBRO[clave]}* ✅\n\n¿Cómo se llama tu negocio?")
        else:
            if texto:
                _log_entrada(numero, "texto", texto)
            await _pedir_rubro(numero, reintento=True)
        return
    if etapa == "nombre":
        if tipo != "text":
            await _decir(numero, "Escríbeme el nombre de tu negocio en un mensaje de texto 🙂")
            return
        limpio = limpiar_nombre(texto)
        if len(limpio) < 2:  # vacío o solo un prefijo («Se llama»): se pide de nuevo
            await _decir(numero, "No logré leer el nombre 🙂 Escríbeme solo cómo se llama tu negocio, por ejemplo: Café Don Pepe")
            return
        _log_entrada(numero, "texto", "".join(ch for ch in texto if ch.isprintable()).strip()[:200])
        rubro = negocio.transaccion(numero, lambda e: (e["perfil"].update(nombre=limpio, etapa="listo"), e["perfil"]["rubro"])[1])
        await _decir(numero, f"¡Listo, *{limpio}*! 🎉 Ya conozco tu rubro.\n\nAhora escríbeme como hablas, por ejemplo:\n"
                             f"{EJEMPLOS.get(rubro, EJEMPLOS['otro'])}\n\n"
                             "También entiendo *notas de voz* y *fotos* de boletas, cuadernos o estantes. "
                             "Si una boleta es ambigua, te preguntaré qué es.\n\n"
                             "📊 Escribe *panel* y te envío tu tablero en vivo para verlo en el navegador.")
        return
    # Primera vez (o documento antiguo sin perfil): saludo y lista de rubros
    negocio.transaccion(numero, lambda e: e["perfil"].update(etapa="rubro"))
    _log_entrada(numero, "texto" if tipo == "text" else tipo, texto or "(mensaje)")
    await _pedir_rubro(numero)


async def procesar(m: dict[str, Any], consultar: Consultar, *, reintentar: bool = False) -> None:
    numero = str(m.get("from", ""))
    try:
        if not _autorizado(numero):
            log.warning("Mensaje de número no autorizado ignorado")
            return
        mid = str(m.get("id", ""))
        tipo = m.get("type")
        inter = m.get("interactive") or {}
        boton = str((inter.get("button_reply") or inter.get("list_reply") or {}).get("id", ""))
        texto = str((m.get("text") or {}).get("body", ""))[:1000] if tipo == "text" else ""
        cmd = " ".join(texto.lower().split())
        procesa_operaciones = tipo in ("text", "image", "audio") and cmd not in (
            CMD_PANEL | CMD_PANEL_NUEVO | CMD_MCP | CMD_MCP_NUEVO | CMD_AYUDA | {"/reiniciar"}
        )
        confirma_operacion = tipo == "interactive" and boton.startswith(("bol:", "conf:"))
        if _excede_limite(numero):
            pendientes = (negocio.leer(numero) or {}).get("mensajes_en_proceso", {})
            if mid not in pendientes:
                await enviar_texto(numero, "Vas muy rápido 😅 Espera un momento y vuelve a escribirme.")
                return
        limite = _entero_env("CUOTA_DIA", 150)
        ahora_ms = int(time.time() * 1000)
        estado = negocio.transaccion(numero, lambda e: _admitir(e, mid, limite, procesa_operaciones or confirma_operacion, ahora_ms))
        if estado == "dup":
            return
        if estado == "cuota":
            await enviar_texto(numero, f"Llegaste al límite de {limite} mensajes de hoy 🙏 Mañana puedes seguir. "
                                       "(Es un tope de la demo para cuidar los costos de IA.)")
            return

        if tipo == "text" and texto.strip().lower() == "/reiniciar":  # volver a empezar (útil en demos)
            _log_entrada(numero, "texto", "/reiniciar")
            negocio.transaccion(numero, lambda e: e.__setitem__("pendiente_reinicio", int(time.time() * 1000)))
            await _decir_botones(numero, "⚠️ Esto borra tus productos, ventas y fiados y vuelve a empezar. ¿Seguro?",
                                 [("reiniciar:si", "Sí, borrar todo"), ("reiniciar:no", "Cancelar")])
            return
        if boton == "reiniciar:no":
            negocio.transaccion(numero, lambda e: e.__setitem__("pendiente_reinicio", None))
            await _decir(numero, "Listo, no borré nada 👍")
            return
        if boton == "reiniciar:si":
            if negocio.transaccion(numero, _reiniciar_si_vigente):
                await _onboarding(numero, None, "text", "", "")
            else:
                await _decir(numero, "Ese pedido de reinicio venció y no borré nada 👍 "
                                     "Si de verdad quieres empezar de cero, escribe */reiniciar* de nuevo.")
            return

        est = negocio.snapshot(numero)
        etapa = est["perfil"].get("etapa")
        if etapa != "listo":
            await _onboarding(numero, etapa, tipo or "", texto, boton)
            return

        if tipo == "text":
            if cmd in CMD_PANEL or cmd in CMD_PANEL_NUEVO:
                await _enviar_panel(numero, revocar=cmd in CMD_PANEL_NUEVO)
                return
            if cmd in CMD_MCP or cmd in CMD_MCP_NUEVO:
                await _enviar_mcp(numero, revocar=cmd in CMD_MCP_NUEVO)
                return
            if cmd in CMD_AYUDA:
                _log_entrada(numero, "texto", texto)
                await _decir(numero, AYUDA)
                return
        if tipo == "interactive":
            await _confirmar(numero, boton, mid=mid if estado == "procesar" else "")
            return
        if tipo not in ("text", "image", "audio"):
            await _decir(numero, "Por ahora entiendo texto, notas de voz y fotos 🙂")
            return

        media = None
        if tipo != "text":
            bloque = m.get(tipo) or {}
            texto = str(bloque.get("caption", ""))[:1000]
            media = await descargar_media(str(bloque.get("id", "")))

        catalogo, fiados = negocio.contexto_para_ia(est)
        perfil = {**est["perfil"], "rubro_nombre": negocio.NOMBRE_RUBRO.get(est["perfil"].get("rubro") or "")}
        seguimiento = Seguimiento(acceso.id_publico(numero) if acceso.disponible() else None,
                                  acceso.id_ejecucion(numero, mid) if acceso.disponible() and mid else None)
        await seguimiento.iniciar()
        try:
            r = await consultar(texto=texto, catalogo=catalogo, fiados=fiados, media=media, perfil=perfil, seguimiento=seguimiento)
            await _responder(numero, r, "voz" if tipo == "audio" else "foto" if tipo == "image" else "texto", texto, seguimiento, mid=mid if estado == "procesar" else "")
        except Exception:
            await seguimiento.finalizar("error")
            raise
        else:
            await seguimiento.finalizar("ok")
    except Exception:  # noqa: BLE001 - el dueño siempre recibe una respuesta amable
        log.exception("Error procesando mensaje de WhatsApp")
        if reintentar:
            raise
        if _autorizado(numero):
            await enviar_texto(numero, "⚠️ No pude procesar tu mensaje ahora. Inténtalo de nuevo en un momento.")


CMD_PANEL = {"panel", "/panel", "mi panel", "ver panel", "tablero"}
CMD_PANEL_NUEVO = {"panel nuevo", "/panel nuevo", "nuevo panel"}
CMD_MCP = {"mcp", "/mcp"}
CMD_MCP_NUEVO = {"mcp nuevo", "/mcp nuevo", "nuevo mcp"}
CMD_AYUDA = {"ayuda", "/ayuda", "help", "menu", "menú"}
AYUDA = ("Así me usas 👇\n"
         "• Escríbeme como hablas: «vendí 3 aceites y fié 2 fideos a Don Pedro»\n"
         "• Mándame una *nota de voz* o una *foto* de tu boleta, cuaderno o estante\n"
         "• *panel*: tu tablero en vivo en el navegador\n"
         "• *panel nuevo*: invalida los enlaces anteriores y te da uno nuevo\n"
         "• *mcp*: token para conectar un cliente MCP a tu tienda\n"
         "• *mcp nuevo*: invalida los tokens MCP anteriores\n"
         "• */reiniciar*: borrar todo y empezar de cero")


VIGENCIA_REINICIO_MS = 5 * 60 * 1000


def _reiniciar_si_vigente(est: dict[str, Any]) -> bool:
    """Borra solo si el dueño pidió /reiniciar hace menos de 5 minutos. Consume el pedido en cualquier caso."""
    ts = est.get("pendiente_reinicio")
    est["pendiente_reinicio"] = None
    ahora = int(time.time() * 1000)
    if not isinstance(ts, (int, float)) or isinstance(ts, bool) or not 0 <= ahora - ts < VIGENCIA_REINICIO_MS:
        return False
    negocio.reiniciar(est)
    return True


def _admitir(est: dict[str, Any], mid: str, limite: int, procesa_operaciones: bool, ahora_ms: int) -> str:
    if mid and mid in est["vistos"]:
        return "dup"

    pendientes = est["mensajes_en_proceso"]
    vencimiento = ahora_ms - 7 * 24 * 60 * 60 * 1000
    for clave, ts in list(pendientes.items()):
        if ts < vencimiento:
            pendientes.pop(clave)
    if mid in pendientes:
        return "procesar"
    if not negocio.usar_cuota(est, limite):
        _marcar_visto(est, mid)
        return "cuota"

    if mid and procesa_operaciones and est["perfil"].get("etapa") == "listo":
        pendientes[mid] = ahora_ms
        return "procesar"
    _marcar_visto(est, mid)
    return "ok"


def _generacion_mcp(est: dict[str, Any], revocar: bool) -> int:
    est["mcp_gen"] = int(est.get("mcp_gen", 0))
    if revocar:
        est["mcp_gen"] += 1
    return int(est["mcp_gen"])


async def _enviar_mcp(numero: str, revocar: bool) -> None:
    _log_entrada(numero, "texto", "mcp nuevo" if revocar else "mcp")
    base = _env("PUBLIC_URL").rstrip("/")
    if not acceso.disponible() or not base.startswith("https://"):
        await _decir(numero, "La conexión MCP todavía no está activada en este servidor.")
        return
    gen = negocio.transaccion(numero, lambda e: _generacion_mcp(e, revocar))
    token = acceso.crear_token(numero, gen, dias=30, alcance="mcp")
    cabecera = "Listo, los tokens MCP anteriores ya no funcionan." if revocar else "Tu conexión MCP"
    await _decir(
        numero,
        f"{cabecera}\nURL: {base}/mcp\nAuthorization: Bearer {token}\n\n"
        "Vence en 30 días. Si lo compartiste, escribe *mcp nuevo*.",
        visible="Token MCP enviado (no se muestra aquí). Vence en 30 días.",
    )


def _generacion(est: dict[str, Any], revocar: bool) -> int:
    if revocar:
        est["panel_gen"] += 1  # los enlaces anteriores dejan de valer
    return int(est["panel_gen"])


async def _enviar_panel(numero: str, revocar: bool) -> None:
    """Enlace personal al panel: token firmado en el fragmento (#t=…), que nunca viaja al servidor."""
    _log_entrada(numero, "texto", "panel nuevo" if revocar else "panel")
    base = config.url_panel_publica(config.ajustes().panel_public_url)
    if not acceso.disponible() or base is None:
        await _decir(numero, "El panel web todavía no está activado en este servidor.")
        return
    gen = negocio.transaccion(numero, lambda e: _generacion(e, revocar))
    url = f"{base}#t={acceso.crear_token(numero, gen)}"
    cabecera = "🔄 Listo, el enlace anterior ya no funciona." if revocar else "📊 *Tu panel en vivo*"
    await _decir(numero, f"{cabecera}\n{url}\n\nEs personal: no lo compartas. Vence en 7 días. "
                         "Si lo compartiste por error, escribe *panel nuevo*.",
                 visible="🔗 Enlace personal al panel enviado (vence en 7 días)")


def _marcar_visto(est: dict[str, Any], mid: str) -> bool:
    if mid and mid in est["vistos"]:
        return False
    est["vistos"] = (est["vistos"] + [mid])[-200:]
    return True


def _registrar_entrada(est: dict[str, Any], r: dict[str, Any], origen: str, texto: str) -> None:
    tr = (r.get("transcripcion") or "").strip()
    if origen == "voz":
        visible = f"🎤 Nota de voz: «{tr}»" if tr else "🎤 Nota de voz"
    elif origen == "foto":
        visible = "📷 Foto" + (f": {texto}" if texto else "") + (f"\nLeí: {tr}" if tr else "")
    else:
        visible = texto
    negocio.log_chat(est, "dueno", visible, origen)
    negocio.log_traza(est, r, origen)


async def _responder(
    numero: str, r: dict[str, Any], origen: str, texto_in: str = "",
    seguimiento: Seguimiento | None = None, *, mid: str = "",
) -> None:
    conf, bol = r.get("confirmacion"), r.get("boleta")
    ops = [] if bol else r.get("operaciones", [])
    consulta = r.get("intencion") == "consulta" and not ops and not bol
    referencia = uuid4().hex
    opciones = conf["opciones"][:3] if conf and not bol and not consulta else []
    pendiente = None
    if bol:
        pendiente = {**bol, "tipo": "boleta", "referencia": referencia}
    elif conf and not consulta:
        pendiente = {"tipo": "confirmacion", "accion": conf["accion"], "opciones": opciones, "referencia": referencia}

    def persistir(e: dict[str, Any]) -> tuple[list[str], list[str]] | None:
        en_proceso = e["mensajes_en_proceso"]
        if mid and mid not in en_proceso:
            return None
        rechazadas: list[str] = []
        lineas, _ = negocio.aplicar_ops(e, ops, origen, rechazadas=rechazadas) if ops else ([], [])
        _registrar_entrada(e, {**r, "operaciones_guardadas": len(lineas)}, origen, texto_in)
        if pendiente is not None:
            e["pendiente"] = pendiente
        if mid:
            en_proceso.pop(mid)
            _marcar_visto(e, mid)
        return lineas, rechazadas

    inicio = time.perf_counter()
    try:
        resultado = negocio.transaccion(numero, persistir)
    except Exception:
        if seguimiento is not None:
            await seguimiento.determinista("persistencia", inicio, "error", "Fallo al guardar operaciones")
        raise
    if resultado is None:
        return
    lineas, rechazadas = resultado
    if seguimiento is not None:
        await seguimiento.determinista("persistencia", inicio, "ok" if lineas else "omitido",
                                        "Operaciones comerciales procesadas" if lineas else "Sin operaciones comerciales guardadas")
    if consulta:
        pie = negocio.resumen(negocio.snapshot(numero))
        await _decir(numero, (r.get("respuesta") + "\n\n" if r.get("respuesta") else "") + pie)
        return
    partes: list[str] = []
    if lineas:
        partes.append((r.get("respuesta") or "✅ Listo, ya lo anoté:") + "\n" + "\n".join(lineas))
    partes.extend(rechazadas)
    if ops:
        est = negocio.snapshot(numero)
        for alerta in est["alertas"][: len(ops)]:
            if time.time() * 1000 - alerta["ts"] < 5000:
                partes.append(f"⚠️ {alerta['texto']}")
    if partes:
        await _decir(numero, "\n\n".join(dict.fromkeys(partes)))
    if bol:
        sug = {"compra": "una *compra de mercadería*", "gasto": "un *gasto del negocio*", "venta": "una *venta tuya*"}[bol["sugerencia"]]
        det = f"\n{bol['resumen']}" if bol.get("resumen") else ""
        await _decir_botones(
            numero,
            f"🧾 Leí una boleta de *{bol['comercio']}* por {negocio.fmt(bol['total'])}.{det}\n\n"
            f"Creo que es {sug}. ¿Cómo la registro?",
            [(f"bol:{referencia}:{eleccion}", titulo) for eleccion, titulo in BOTONES_BOLETA.items()])
    elif conf:
        await _decir_botones(numero, conf["pregunta"], [(f"conf:{referencia}:{i}", o["etiqueta"]) for i, o in enumerate(opciones)])
    elif not partes:
        await _decir(numero, (r.get("respuesta") or "No encontré ventas, gastos ni fiados en tu mensaje.")
                     + "\nPrueba: «vendí 3 aceites y fié 2 fideos a Don Pedro».")


BOTONES_BOLETA = {"compra": "Compra (stock)", "gasto": "Gasto del negocio", "venta": "Fue una venta"}


def _ops_boleta(p: dict[str, Any], eleccion: str) -> list[dict[str, Any]]:
    items, total, comercio = p.get("items") or [], float(p.get("total") or 0), str(p.get("comercio") or "Comercio")
    if eleccion == "compra":
        if items:
            return [{"tipo": "compra", "proveedor": comercio, "items": items, "total": total}]
        return [{"tipo": "gasto", "concepto": f"Compra en {comercio}"[:60], "monto": total}]
    if eleccion == "venta":
        if items:
            return [{"tipo": "venta", "producto": it["producto"], "cantidad": it["cantidad"]} for it in items]
        return [{"tipo": "ingreso", "concepto": (p.get("resumen") or f"Boleta {comercio}")[:60], "monto": total}]
    return [{"tipo": "gasto", "concepto": comercio[:60], "monto": total}]


async def _confirmar(numero: str, boton_id: str, *, mid: str = "") -> None:
    if boton_id.startswith("fn:"):
        partes = boton_id.split(":", 2)
        if len(partes) == 3 and partes[1] in ("ok", "no"):
            await _decir(numero, mcp_app.resolver_aprobacion(numero, partes[2], partes[1] == "ok"))
        return
    prefijo, _, resto = boton_id.partition(":")
    if prefijo not in ("bol", "conf"):
        return
    referencia, _, eleccion = resto.partition(":")
    es_boleta = prefijo == "bol"
    tipo = "boleta" if es_boleta else "confirmacion"
    aviso = "Esa boleta ya no está pendiente." if es_boleta else "Esa confirmación ya no está vigente."
    def resolver(e: dict[str, Any]) -> str:
        if not re.fullmatch(r"[0-9a-f]{32}", referencia) or not eleccion:
            return aviso
        p = e.get("pendiente")
        if not isinstance(p, dict) or p.get("tipo") != tipo or p.get("referencia") != referencia:
            return aviso
        if es_boleta:
            if eleccion not in BOTONES_BOLETA:
                return aviso
            error = discrepancia_boleta(p, eleccion, e["inventario"])
            if error:
                e["pendiente"] = None
                return error
            lineas, _ = negocio.aplicar_ops(e, _ops_boleta(p, eleccion), "boleta")
            negocio.log_chat(e, "dueno", f"🔘 Es: {eleccion}", "boton")
        else:
            op = next((o for i, o in enumerate(p["opciones"]) if str(i) == eleccion), None)
            if op is None:
                return aviso
            acc = p["accion"]
            lineas, _ = negocio.aplicar_ops(e, [{"tipo": acc["tipo"], "producto": op["producto"],
                                                 "cantidad": acc["cantidad"], "cliente": acc.get("cliente")}], "confirmación")
            negocio.log_chat(e, "dueno", f"🔘 {op.get('etiqueta') or 'Opción elegida'}", "boton")
        e["pendiente"] = None
        if lineas:
            negocio.log_traza(e, {"intencion": tipo, "operaciones_guardadas": len(lineas)}, "boton")
        exito = "✅ Registrado:" if es_boleta else "✅ Confirmado:"
        return exito + "\n" + "\n".join(lineas) if lineas else aviso

    def completar(e: dict[str, Any]) -> str | None:
        if mid and mid not in e["mensajes_en_proceso"]:
            return None
        respuesta = resolver(e)
        if mid:
            e["mensajes_en_proceso"].pop(mid)
            _marcar_visto(e, mid)
        return respuesta

    respuesta = negocio.transaccion(numero, completar)
    if respuesta is not None:
        await _decir(numero, respuesta)
