import asyncio
import json

import pytest
from conftest import NUMERO
from mcp import Client
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver.exceptions import ToolError

from app.modules.acceso import application as acceso
from app.modules.mcp import application as mcp_app
from app.modules.mcp.auth import verificador
from app.modules.mcp.funciones.interprete import EjecucionRechazada, ejecutar
from app.modules.mcp.funciones.repositorio import devolver_cupo, proyectar_fuente
from app.modules.mcp.funciones.spec import validar_spec
from app.modules.negocio import application as negocio

OTRA = "51900000099"
SPEC = {
    "nombre": "stock_bajo",
    "descripcion": "Productos con stock bajo",
    "input_schema": {"type": "object", "additionalProperties": False, "properties": {}, "required": []},
    "plan": [
        {"primitiva": "filtrar", "args": {"fuente": "inventario", "campo": "stock", "op": "lte", "valor": 20}},
        {"primitiva": "proyectar", "args": {"campos": ["clave", "nombre", "stock"]}},
    ],
}


def _usuario(numero: str) -> AuthenticatedUser:
    return AuthenticatedUser(AccessToken(token="redacted", client_id=numero, scopes=["mcp"], subject=numero))


def _correr(numero: str, accion):
    async def _interno():
        marca = auth_context_var.set(_usuario(numero))
        try:
            async with Client(mcp_app.obtener_servidor(), cache=None, mode="auto") as cliente:
                return await accion(cliente)
        finally:
            auth_context_var.reset(marca)

    return asyncio.run(_interno())


def _preparar_otra() -> None:
    def alta(est):
        negocio.aplicar_rubro(est, "bodega")
        est["perfil"].update(nombre="Bodega Sur", etapa="listo")

    negocio.transaccion(OTRA, alta)


def test_discover_anuncia_la_revision_2026_07_28():
    async def accion(cliente):
        resultado = cliente.session.discover_result
        assert resultado is not None and "2026-07-28" in resultado.supported_versions
        assert "GemMype" in json.dumps(resultado.model_dump(mode="json"))

    _correr(NUMERO, accion)


def test_token_ausente_invalido_de_panel_o_revocado_da_401(cliente_app, tienda_lista):
    assert cliente_app.post("/mcp").status_code == 401
    assert cliente_app.post("/mcp", headers={"Authorization": "Bearer no-es-un-token"}).status_code == 401
    panel = acceso.crear_token(tienda_lista, 0, alcance="panel")
    assert cliente_app.post("/mcp", headers={"Authorization": f"Bearer {panel}"}).status_code == 401
    mcp = acceso.crear_token(tienda_lista, 0, alcance="mcp")
    negocio.transaccion(tienda_lista, lambda e: e.__setitem__("mcp_gen", 1))
    assert cliente_app.post("/mcp", headers={"Authorization": f"Bearer {mcp}"}).status_code == 401
    assert asyncio.run(verificador.verify_token("basura")) is None


def test_un_token_mcp_no_abre_el_panel(cliente_app, tienda_lista):
    token = acceso.crear_token(tienda_lista, 0, alcance="mcp")
    assert cliente_app.get("/api/panel", headers={"x-panel-token": token}).status_code == 401


def test_el_comando_mcp_no_copia_el_token_al_chat(chat_app, enviados, tienda_lista):
    enviados.clear()
    chat_app.texto("mcp")
    mensaje = enviados[-1][1]
    assert "Authorization: Bearer " in mensaje and "/mcp" in mensaje
    token = mensaje.split("Bearer ", 1)[1].split()[0]
    assert acceso.leer_token(token)["s"] == "mcp"
    assert not any(token in x["texto"] or "Bearer" in x["texto"] for x in negocio.leer(NUMERO)["chat"])
    chat_app.texto("mcp nuevo")
    assert asyncio.run(verificador.verify_token(token)) is None


def test_una_tienda_no_lee_datos_de_otra(tienda_lista):
    _preparar_otra()

    async def inventario(cliente):
        return (await cliente.call_tool("ver_inventario", {})).content[0].text

    texto_a = _correr(NUMERO, inventario)
    texto_b = _correr(OTRA, inventario)
    assert "cafe" in texto_a and "arroz" not in texto_a
    assert "arroz" in texto_b and "cafe" not in texto_b


def test_escritura_rechaza_rango_stock_producto_y_clave_repetida(tienda_lista):
    async def vender(cliente, cantidad, clave):
        return await cliente.call_tool("registrar_venta", {"producto": "cafe", "cantidad": cantidad, "idempotency_key": clave})

    async def accion(cliente):
        fuera = await vender(cliente, 10001, "clave-rango-1")
        fantasma = await cliente.call_tool("registrar_venta", {"producto": "unicornio", "cantidad": 1, "idempotency_key": "clave-nada-01"})
        de_mas = await vender(cliente, 100, "clave-stock-1")
        bien = await vender(cliente, 2, "clave-venta-1")
        otra = await vender(cliente, 2, "clave-venta-1")
        return fuera, fantasma, de_mas, bien, otra

    fuera, fantasma, de_mas, bien, otra = _correr(NUMERO, accion)
    assert fuera.is_error and fantasma.is_error and de_mas.is_error and otra.is_error
    assert not bien.is_error
    assert negocio.leer(NUMERO)["inventario"]["cafe"]["stock"] == 53
    assert [c["clave"] for c in negocio.leer(NUMERO)["claves_idempotencia"]] == ["clave-venta-1"]


def test_abono_no_supera_la_deuda_y_el_gasto_es_idempotente(tienda_lista):
    async def accion(cliente):
        grande = await cliente.call_tool("registrar_abono", {"cliente": "Carlos", "monto": 1000, "idempotency_key": "clave-abono-1"})
        justo = await cliente.call_tool("registrar_abono", {"cliente": "Carlos", "monto": 10, "idempotency_key": "clave-abono-2"})
        gasto = await cliente.call_tool("registrar_gasto", {"concepto": "Hielo", "monto": 12, "idempotency_key": "clave-gasto-1"})
        repetido = await cliente.call_tool("registrar_gasto", {"concepto": "Hielo", "monto": 12, "idempotency_key": "clave-gasto-1"})
        distinta = await cliente.call_tool("registrar_gasto", {"concepto": "Otro", "monto": 4, "idempotency_key": "clave-gasto-1"})
        return grande, justo, gasto, repetido, distinta

    grande, justo, gasto, repetido, distinta = _correr(NUMERO, accion)
    assert grande.is_error and repetido.is_error and distinta.is_error
    assert not justo.is_error and not gasto.is_error
    assert negocio.leer(NUMERO)["fiados"]["Carlos"] == 20
    assert sum(1 for m in negocio.leer(NUMERO)["movimientos"] if m["tipo"] == "gasto") == 1


def test_spec_maliciosa_no_se_guarda_ni_se_ejecuta():
    assert validar_spec({**SPEC, "plan": [{"primitiva": "registrar_venta", "args": {"fuente": "inventario"}}]})
    assert validar_spec({**SPEC, "plan": SPEC["plan"] * 6})
    datos = {"inventario": [{"clave": str(i), "stock": i} for i in range(501)], "movimientos": [], "fiados": []}
    with pytest.raises(EjecucionRechazada):
        ejecutar(SPEC, datos.__getitem__)
    spec_lenta = {**SPEC, "plan": SPEC["plan"] + [{"primitiva": "contar", "args": {}}]}
    marcas = iter([0, 0, 5])
    with pytest.raises(EjecucionRechazada, match="tiempo"):
        ejecutar(spec_lenta, lambda fuente: [{"clave": "cafe", "nombre": "Café", "stock": 1}], ahora=lambda: next(marcas))


def test_interprete_mide_tambien_el_ultimo_paso():
    spec = {**SPEC, "plan": [{"primitiva": "contar", "args": {"fuente": "fiados"}}]}
    marcas = iter([0, 0, 1.01])
    with pytest.raises(EjecucionRechazada, match="tiempo"):
        ejecutar(spec, lambda fuente: [], ahora=lambda: next(marcas))


def test_interprete_proyecta_solo_la_fuente_elegida_y_respeta_el_limite():
    class SinProyectar(dict):
        def items(self):
            pytest.fail("No debe proyectar esa fuente")

    filas = SinProyectar({f"p{i}": {} for i in range(501)})
    estado = {"inventario": filas, "fiados": {"Carlos": 30}}

    def cargar(fuente):
        return proyectar_fuente(estado, fuente, max_filas=500)

    contar = {**SPEC, "plan": [{"primitiva": "contar", "args": {"fuente": "fiados"}}]}
    assert ejecutar(contar, cargar) == [{"cantidad": 1}]
    with pytest.raises(EjecucionRechazada, match="límite de filas"):
        ejecutar(SPEC, cargar)


@pytest.mark.parametrize("valor", ["12", True, float("nan"), 10**400])
def test_interprete_rechaza_argumento_numerico_invalido(valor):
    spec = {**SPEC, "input_schema": {**SPEC["input_schema"], "properties": {"minimo": {"type": "number"}}, "required": ["minimo"]}}
    with pytest.raises(EjecucionRechazada, match="argumento"):
        ejecutar(spec, lambda fuente: [], {"minimo": valor})


def test_cupo_se_reserva_antes_del_constructor_y_limita_llamadas_paralelas(tienda_lista, monkeypatch):
    llamadas = 0

    async def construir(_descripcion):
        nonlocal llamadas
        llamadas += 1
        numero = llamadas
        await asyncio.sleep(0)
        return {**SPEC, "nombre": f"funcion_{numero}"}

    monkeypatch.setattr(mcp_app, "_constructor", construir)
    monkeypatch.setattr(mcp_app, "_notificar", None)

    async def lanzar():
        return await asyncio.gather(
            *(mcp_app.proponer(NUMERO, f"pedido {i}") for i in range(25)),
            return_exceptions=True,
        )

    resultados = asyncio.run(lanzar())
    assert llamadas == 10
    assert sum(isinstance(r, str) for r in resultados) == 10
    assert negocio.leer(NUMERO)["propuestas_dia"]["n"] == 10


def test_fallo_o_timeout_del_constructor_devuelve_el_cupo(tienda_lista, monkeypatch):
    async def fallar(_descripcion):
        raise RuntimeError("detalle sensible")

    monkeypatch.setattr(mcp_app, "_constructor", fallar)
    with pytest.raises(Exception, match="No pude armar"):
        asyncio.run(mcp_app.proponer(NUMERO, "primera"))
    assert negocio.leer(NUMERO)["propuestas_dia"]["n"] == 0

    async def invalida(_descripcion):
        return {**SPEC, "plan": [{"primitiva": "borrar", "args": {"fuente": "inventario"}}]}

    monkeypatch.setattr(mcp_app, "_constructor", invalida)
    with pytest.raises(Exception, match="primitiva desconocida"):
        asyncio.run(mcp_app.proponer(NUMERO, "maliciosa"))
    assert negocio.leer(NUMERO)["propuestas_dia"]["n"] == 0

    async def demorar(_descripcion):
        await asyncio.sleep(0.05)
        return SPEC

    monkeypatch.setattr(mcp_app, "_constructor", demorar)
    monkeypatch.setattr(mcp_app, "_CONSTRUCTOR_TIMEOUT", 0.001)
    with pytest.raises(Exception, match="No pude armar"):
        asyncio.run(mcp_app.proponer(NUMERO, "segunda"))
    assert negocio.leer(NUMERO)["propuestas_dia"]["n"] == 0


def test_cancelar_propuesta_devuelve_cupo_sin_guardar(tienda_lista, monkeypatch):
    async def lanzar():
        inicio = asyncio.Event()

        async def construir(_descripcion):
            inicio.set()
            await asyncio.Future()

        monkeypatch.setattr(mcp_app, "_constructor", construir)
        tarea = asyncio.create_task(mcp_app.proponer(NUMERO, "primera"))
        await inicio.wait()
        assert negocio.leer(NUMERO)["propuestas_dia"]["n"] == 1
        tarea.cancel()
        with pytest.raises(asyncio.CancelledError):
            await tarea

    asyncio.run(lanzar())
    est = negocio.leer(NUMERO)
    assert est["propuestas_dia"]["n"] == 0 and not est["funciones"]


def test_devolver_cupo_no_toca_reservas_del_dia_siguiente():
    est = {"propuestas_dia": {"dia": "2026-12-13", "n": 2}}
    devolver_cupo(est, "2026-12-12")
    assert est["propuestas_dia"]["n"] == 2
    devolver_cupo(est, "2026-12-13")
    assert est["propuestas_dia"]["n"] == 1


def test_respuesta_invalida_del_constructor_no_guarda_ni_consume_cupo(tienda_lista, monkeypatch):
    async def construir(_descripcion):
        return {**SPEC, "input_schema": {**SPEC["input_schema"], "required": [["umbral"]]}}

    monkeypatch.setattr(mcp_app, "_constructor", construir)
    with pytest.raises(ToolError, match="required inválido"):
        asyncio.run(mcp_app.proponer(NUMERO, "pedido"))
    est = negocio.leer(NUMERO)
    assert est["propuestas_dia"]["n"] == 0 and not est["funciones"]


@pytest.mark.parametrize("falla_con_excepcion", [False, True])
def test_propuesta_sigue_pendiente_si_whatsapp_no_confirma(tienda_lista, monkeypatch, falla_con_excepcion):
    async def avisar(numero, texto, opciones):
        if falla_con_excepcion:
            raise RuntimeError("detalle interno")
        return False

    monkeypatch.setattr(mcp_app, "_constructor", lambda descripcion: _spec_async())
    monkeypatch.setattr(mcp_app, "_notificar", avisar)
    respuesta = asyncio.run(mcp_app.proponer(NUMERO, "pedido"))
    assert "No se pudo confirmar" in respuesta and "detalle interno" not in respuesta
    assert negocio.leer(NUMERO)["propuestas_dia"]["n"] == 1
    with pytest.raises(ToolError, match="ya existe"):
        asyncio.run(mcp_app.proponer(NUMERO, "reintento"))
    est = negocio.leer(NUMERO)
    assert est["propuestas_dia"]["n"] == 1
    assert [f["estado"] for f in est["funciones"].values()] == ["propuesta"]


def test_propuesta_no_se_lista_y_la_activa_solo_sale_en_su_tienda(tienda_lista, monkeypatch, chat_app):
    _preparar_otra()
    monkeypatch.setattr(mcp_app, "_constructor", lambda descripcion: _spec_async())
    avisos = []

    async def avisar(numero, texto, opciones):
        avisos.append((numero, texto, opciones))
        return True

    monkeypatch.setattr(mcp_app, "_notificar", avisar)

    async def proponer(cliente):
        return await cliente.call_tool("proponer_funcion", {"descripcion": "quiero ver el stock bajo"})

    resultado = _correr(NUMERO, proponer)
    assert not resultado.is_error and avisos and avisos[0][0] == NUMERO
    assert SPEC["descripcion"] in avisos[0][1] and "filtrar" in avisos[0][1]
    funcion_id = avisos[0][2][0][0].split(":")[-1]
    assert negocio.leer(NUMERO)["funciones"][funcion_id]["estado"] == "propuesta"

    async def nombres(cliente):
        listado = await cliente.list_tools()
        return [t.name for t in listado.tools]

    assert "custom_stock_bajo" not in _correr(NUMERO, nombres)
    chat_app.boton(f"fn:ok:{funcion_id}")
    assert negocio.leer(NUMERO)["funciones"][funcion_id]["estado"] == "activa"
    assert "custom_stock_bajo" in _correr(NUMERO, nombres)
    assert "custom_stock_bajo" not in _correr(OTRA, nombres)

    async def invocar(cliente):
        return await cliente.call_tool("custom_stock_bajo", {})

    propia = _correr(NUMERO, invocar)
    ajena = _correr(OTRA, invocar)
    assert not propia.is_error and "cafe" not in propia.content[0].text
    assert ajena.is_error


async def _spec_async():
    return SPEC


def test_recurso_y_prompt_salen_de_la_tienda_del_token(tienda_lista):
    async def accion(cliente):
        recurso = await cliente.read_resource("tienda://kpis/hoy")
        prompt = await cliente.get_prompt("cierre_de_caja")
        return recurso, prompt

    recurso, prompt = _correr(NUMERO, accion)
    assert "ventas" in recurso.contents[0].text
    assert "cierre de caja" in prompt.messages[0].content.text.lower()


def test_host_ajeno_recibe_403(cliente_app, tienda_lista):
    assert cliente_app.post("/mcp", headers={"host": "evil.example"}).status_code == 403


def test_transporte_mcp_moderno_admite_el_host_del_tunel_sin_sesion(cliente_app, tienda_lista, monkeypatch):
    host = "gemmype.trycloudflare.com"
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", host)
    monkeypatch.setenv("MCP_ALLOWED_ORIGINS", f"https://{host}")
    token = acceso.crear_token(tienda_lista, 0, alcance="mcp")
    cabeceras = {
        "Host": host, "Origin": f"https://{host}", "Authorization": f"Bearer {token}",
        "Accept": "application/json, text/event-stream", "Mcp-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/list",
    }
    meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}
    cuerpo = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": meta}}
    assert cliente_app.post("/mcp", json=cuerpo, headers={**cabeceras, "Origin": "https://otro.example"}).status_code == 403
    r = cliente_app.post("/mcp", json=cuerpo, headers=cabeceras)
    assert r.status_code == 200 and "Mcp-Session-Id" not in r.headers
    assert len(r.json()["result"]["tools"]) == 10


def test_cuerpo_mcp_mayor_a_un_mib_recibe_413(cliente_app, tienda_lista):
    token = acceso.crear_token(tienda_lista, 0, alcance="mcp")
    respuesta = cliente_app.post(
        "/mcp",
        content=b"x" * (1024 * 1024 + 1),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    assert respuesta.status_code == 413
