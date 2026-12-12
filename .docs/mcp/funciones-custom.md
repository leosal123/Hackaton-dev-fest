# Funciones custom

Una función custom es una spec de solo lectura, guardada dentro del documento de la tienda (`funciones`, `funciones_rev`, `propuestas_dia`). No hay subcolección: el JSON local y la transacción de Firestore siguen siendo atómicos. El intérprete no ejecuta código generado y no recibe el chat, los tokens ni el teléfono.

## Spec

El objeto tiene exactamente estas claves: `nombre`, `descripcion`, `input_schema`, `plan`. Cualquier clave de más se rechaza.

- `nombre`: 1 a 40 caracteres. El slug público es `custom_<nombre>` en minúsculas, sin tildes, `[a-z][a-z0-9_]{0,31}`.
- `descripcion`: 1 a 500 caracteres. Es un dato, no una instrucción que el servidor ejecute.
- `input_schema`: objeto cerrado (`additionalProperties: false`), como máximo 8 propiedades, cada una `{type}` con tipo `string`, `number` o `integer`.
- `plan`: de 1 a 10 pasos `{primitiva, args}`. Solo el primer paso elige `fuente`: `inventario`, `movimientos` o `fiados`.

Un argumento del usuario entra como `{"$": "nombre_de_la_propiedad"}`. Los argumentos numéricos deben ser finitos y estar entre −1 000 000 y 1 000 000. No hay `eval`.

## Primitivas

| Primitiva | Args |
|---|---|
| `filtrar` | `campo`, `op` (`eq`, `ne`, `gt`, `lt`, `gte`, `lte`, `contiene`), `valor` |
| `ordenar` | `campo`, `direccion` opcional (`asc` o `desc`) |
| `agrupar` | `campo` |
| `sumar` | `campo` |
| `contar` | ninguno, además de `fuente` en el primer paso |
| `top_n` | `n` entero de 1 a 50, o una referencia `{"$": …}` |
| `proyectar` | `campos`, lista de 1 a 8 campos permitidos |

Campos permitidos: `clave`, `nombre`, `unidad`, `precio`, `stock`, `costo`, `minimo`, `tipo`, `descripcion`, `monto`, `margen`, `producto`, `cantidad`, `cliente`, `ts`, `grupo`, `total`.

Una primitiva desconocida, un intento de escritura o un paso de más se rechaza al validar. Solo se proyecta la fuente elegida; si supera 500 filas se rechaza antes de proyectarla. El presupuesto de 1 segundo incluye la proyección y se comprueba antes de cada paso y después del último, sin interrumpir una primitiva a mitad de ejecución.

## Estados y cupos

| Estado | `tools/list` | Se puede invocar |
|---|---|---|
| `propuesta` | no | no |
| `activa` | solo con el token de esa tienda | sí, y se vuelve a comprobar que sigue activa |
| `archivada` | no | no |

Como máximo 20 funciones no archivadas y 10 propuestas por día. `/reiniciar` borra `funciones`, `funciones_rev` y `propuestas_dia`. No borra `mcp_gen` ni `panel_gen`.

## Aprobación

1. El cliente llama a `proponer_funcion(descripcion)`.
2. El constructor (puerto `usar_constructor`; por defecto Gemini) devuelve JSON. Si la spec no es válida, la construcción falla o se cancela antes de guardar, no queda una propuesta y se devuelve la reserva al día en que se tomó.
3. Si es válida, queda en `propuesta` y WhatsApp manda el texto completo, los nombres de los pasos y los botones `fn:ok:<8 hex>` y `fn:no:<8 hex>`. Si no se confirma la entrega, MCP devuelve el ID y avisa que no se pudo confirmar; la propuesta sigue pendiente. No usa el hueco `pendiente` de las boletas. La descripción no se ejecuta: el dueño la ve antes de que pase a ser la descripción de la tool.
4. Aprobar la pasa a `activa` y sube `funciones_rev`. Rechazar la archiva.

El panel puede llamar al mismo servicio `resolver_aprobacion`. La pantalla de aprobación del panel es de la fase B4.
