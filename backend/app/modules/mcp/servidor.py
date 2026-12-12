"""MCPServer stateless. Las tools custom se arman por request, no en una lista global."""

from __future__ import annotations

from typing import Any

from mcp.server.auth.settings import AuthSettings
from mcp.server.caching import CacheHint
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, ListPromptsResult, ListResourcesResult, ListToolsResult, TextContent
from mcp_types import Tool as MCPTool
from pydantic import AnyHttpUrl

from app.modules.mcp import application, prompts, tools_escritura, tools_lectura
from app.modules.mcp.auth import tienda_actual, verificador

_CACHE = {
    "tools/list": CacheHint(ttl_ms=0, scope="private"),
    "resources/list": CacheHint(ttl_ms=0, scope="private"),
    "prompts/list": CacheHint(ttl_ms=0, scope="private"),
}


class ServidorGemMype(MCPServer):
    def _tool_input_schema(self, name: str) -> dict[str, Any] | None:
        fijo = super()._tool_input_schema(name)
        return fijo if fijo is not None else application.esquema_custom(name)

    async def list_tools(self) -> list[MCPTool]:
        fijas = await super().list_tools()
        extra = [
            MCPTool(name=item["nombre"], description=item["descripcion"], input_schema=item["esquema"])
            for item in application.herramientas_custom()
        ]
        return fijas + extra

    async def _handle_list_tools(self, ctx: Any, params: Any) -> ListToolsResult:
        return ListToolsResult(tools=await self.list_tools(), ttl_ms=application.revision_actual(), cache_scope="private")

    async def _handle_list_resources(self, ctx: Any, params: Any) -> ListResourcesResult:
        resultado = await super()._handle_list_resources(ctx, params)
        return resultado.model_copy(update={"ttl_ms": 0, "cache_scope": "private"})

    async def _handle_list_prompts(self, ctx: Any, params: Any) -> ListPromptsResult:
        resultado = await super()._handle_list_prompts(ctx, params)
        return resultado.model_copy(update={"ttl_ms": 0, "cache_scope": "private"})

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        if name.startswith("custom_"):
            try:
                texto = application.invocar_custom(tienda_actual(), name, arguments)
            except ToolError as e:
                return CallToolResult(content=[TextContent(type="text", text=str(e))], is_error=True)
            return CallToolResult(content=[TextContent(type="text", text=texto)], is_error=False)
        return await super().call_tool(name, arguments, context)


def construir() -> ServidorGemMype:
    servidor = ServidorGemMype(
        name="GemMype",
        version="0.1.0",
        instructions="Atiendes una sola tienda: la del token. Las funciones custom solo leen.",
        token_verifier=verificador,
        auth=AuthSettings(
            issuer_url=AnyHttpUrl("https://gemmype.local"),
            resource_server_url=AnyHttpUrl("https://gemmype.local/mcp"),
            required_scopes=["mcp"],
            validate_token_resource=False,
        ),
        cache_hints=_CACHE,
    )
    _registrar_fijas(servidor)
    return servidor


def _registrar_fijas(servidor: ServidorGemMype) -> None:
    servidor.tool(description="Inventario de esta tienda.")(tools_lectura.ver_inventario)
    servidor.tool(description="Ventas, gastos, margen y deuda de hoy.")(tools_lectura.ver_kpis_hoy)
    servidor.tool(description="Fiados pendientes de esta tienda.")(tools_lectura.ver_fiados)
    servidor.tool(description="Últimos movimientos de esta tienda.")(tools_lectura.ver_movimientos)
    servidor.tool(description="Resumen de hoy en texto.")(tools_lectura.resumen_del_dia)
    servidor.tool(description="Registra una venta al contado. cantidad es un entero y el stock debe alcanzar. idempotency_key evita duplicados.")(tools_escritura.registrar_venta)
    servidor.tool(description="Registra un gasto. idempotency_key evita duplicados.")(tools_escritura.registrar_gasto)
    servidor.tool(description="Registra un abono de un cliente que ya debe. idempotency_key evita duplicados.")(tools_escritura.registrar_abono)
    servidor.tool(description="Guarda el conteo absoluto del estante, no un delta. idempotency_key evita duplicados.")(tools_escritura.ajustar_stock)
    servidor.tool(description="Propone una función de solo lectura. No queda usable hasta que el dueño la apruebe.")(tools_escritura.proponer_funcion)
    servidor.resource("tienda://inventario", mime_type="application/json")(tools_lectura.ver_inventario)
    servidor.resource("tienda://fiados", mime_type="application/json")(tools_lectura.ver_fiados)
    servidor.resource("tienda://kpis/hoy", mime_type="application/json")(tools_lectura.ver_kpis_hoy)
    servidor.prompt(description="Cierre de caja con los números de hoy.")(prompts.cierre_de_caja)
    servidor.prompt(description="Productos en el mínimo o por debajo.")(prompts.reponer_stock)
    servidor.prompt(description="Fiados pendientes para cobrar.")(prompts.cobrar_fiados)
