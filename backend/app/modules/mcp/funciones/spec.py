"""Spec declarativa de una función custom: solo lectura y schema cerrado."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

PRIMITIVAS = ("filtrar", "ordenar", "agrupar", "sumar", "contar", "top_n", "proyectar")
FUENTES = ("inventario", "movimientos", "fiados")
CAMPOS = {
    "clave", "nombre", "unidad", "precio", "stock", "costo", "minimo",
    "tipo", "descripcion", "monto", "margen", "producto", "cantidad", "cliente", "ts",
    "grupo", "total",
}
OPERADORES = ("eq", "ne", "gt", "lt", "gte", "lte", "contiene")
MAX_PASOS = 10
MAX_PROPIEDADES = 8
_NOMBRE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_CLAVES_SPEC = {"nombre", "descripcion", "input_schema", "plan"}
_CLAVES_PASO = {"primitiva", "args"}
_CLAVES_SCHEMA = {"type", "additionalProperties", "properties", "required"}


def slug_de(nombre: str) -> str:
    base = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "_", base.lower()).strip("_")[:32]
    if not _NOMBRE.match(base):
        return ""
    return f"custom_{base}"


def validar_spec(spec: Any) -> str | None:
    if not isinstance(spec, dict) or set(spec) != _CLAVES_SPEC:
        return "la spec tiene claves de más o de menos"
    nombre, descripcion, esquema, plan = spec["nombre"], spec["descripcion"], spec["input_schema"], spec["plan"]
    if not isinstance(nombre, str) or not _NOMBRE.match(_normalizar_nombre(nombre)) or len(nombre) > 40:
        return "nombre inválido"
    if not isinstance(descripcion, str) or not descripcion.strip() or len(descripcion) > 500:
        return "descripción inválida"
    error = _validar_esquema(esquema)
    if error:
        return error
    if not isinstance(plan, list) or not 1 <= len(plan) <= MAX_PASOS:
        return "el plan debe tener entre 1 y 10 pasos"
    propiedades = set(esquema.get("properties") or {})
    for i, paso in enumerate(plan):
        error = _validar_paso(paso, i == 0, propiedades)
        if error:
            return error
    return None


def _normalizar_nombre(nombre: str) -> str:
    base = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", base.lower()).strip("_")[:32]


def _validar_esquema(esquema: Any) -> str | None:
    if not isinstance(esquema, dict) or set(esquema) - _CLAVES_SCHEMA:
        return "input_schema inválido"
    if esquema.get("type") != "object" or esquema.get("additionalProperties") is not False:
        return "input_schema debe ser un objeto cerrado"
    propiedades = esquema.get("properties", {})
    if not isinstance(propiedades, dict) or len(propiedades) > MAX_PROPIEDADES:
        return "input_schema tiene propiedades de más"
    for clave, definicion in propiedades.items():
        if not isinstance(clave, str) or not _NOMBRE.fullmatch(clave) or not isinstance(definicion, dict) or set(definicion) != {"type"}:
            return "propiedad de entrada inválida"
        if definicion.get("type") not in ("string", "number", "integer"):
            return "tipo de entrada inválido"
    requeridas = esquema.get("required", [])
    if not isinstance(requeridas, list) or any(not isinstance(r, str) or r not in propiedades for r in requeridas) or len(set(requeridas)) != len(requeridas):
        return "required inválido"
    return None


def _validar_paso(paso: Any, primero: bool, propiedades: set[str]) -> str | None:
    if not isinstance(paso, dict) or set(paso) != _CLAVES_PASO:
        return "paso inválido"
    primitiva, args = paso["primitiva"], paso["args"]
    if primitiva not in PRIMITIVAS or not isinstance(args, dict):
        return "primitiva desconocida o de escritura"
    if "fuente" in args and not primero:
        return "solo el primer paso elige la fuente"
    if primero and args.get("fuente") not in FUENTES:
        return "fuente inválida"
    error = _validar_args(primitiva, args, propiedades)
    return error


def _validar_args(primitiva: str, args: dict[str, Any], propiedades: set[str]) -> str | None:
    permitidas = {
        "filtrar": {"fuente", "campo", "op", "valor"},
        "ordenar": {"fuente", "campo", "direccion"},
        "agrupar": {"fuente", "campo"},
        "sumar": {"fuente", "campo"},
        "contar": {"fuente"},
        "top_n": {"fuente", "n"},
        "proyectar": {"fuente", "campos"},
    }[primitiva]
    if set(args) - permitidas or (primitiva != "contar" and set(args) <= {"fuente"}):
        return "argumentos del paso inválidos"
    if primitiva in ("filtrar", "ordenar", "agrupar", "sumar"):
        campo = args.get("campo")
        if not isinstance(campo, str) or campo not in CAMPOS:
            return "campo no permitido"
    if primitiva == "filtrar":
        if args.get("op") not in OPERADORES or not _valor_ok(args.get("valor"), propiedades):
            return "filtro inválido"
    if primitiva == "ordenar" and args.get("direccion", "asc") not in ("asc", "desc"):
        return "dirección inválida"
    if primitiva == "top_n" and not _tope_ok(args.get("n"), propiedades):
        return "top_n inválido"
    if primitiva == "proyectar":
        campos = args.get("campos")
        if not isinstance(campos, list) or not 1 <= len(campos) <= 8 or any(not isinstance(c, str) or c not in CAMPOS for c in campos):
            return "proyección inválida"
    return None


def _valor_ok(valor: Any, propiedades: set[str]) -> bool:
    if isinstance(valor, dict):
        return set(valor) == {"$"} and isinstance(valor["$"], str) and valor["$"] in propiedades
    if isinstance(valor, bool):
        return False
    if isinstance(valor, (int, float)):
        return abs(valor) <= 1_000_000
    return isinstance(valor, str) and len(valor) <= 80


def _tope_ok(n: Any, propiedades: set[str]) -> bool:
    if isinstance(n, dict):
        return set(n) == {"$"} and isinstance(n["$"], str) and n["$"] in propiedades
    return isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= 50
