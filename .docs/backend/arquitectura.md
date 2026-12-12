# Arquitectura del backend

GemMype organiza su backend como un monolito modular. FastAPI publica la API, el webhook de WhatsApp y el servidor MCP en el mismo proceso. React se sirve por separado y lee la API del panel. En local se usan un almacén JSON y una cola inline. La configuración de nube selecciona Firestore, Cloud Tasks y Vertex AI.

| Módulo | Responsabilidad |
|---|---|
| `acceso` | Firma y valida credenciales HMAC con alcance de panel o MCP. |
| `agentes` | Ejecuta ADK y valida las operaciones propuestas. |
| `cola` | Adapta el procesamiento local y Cloud Tasks. |
| `mcp` | Expone herramientas y recursos por tienda bajo `/mcp`. |
| `negocio` | Aplica las reglas, guarda movimientos y mantiene el estado de cada tienda. |
| `panel` | Autoriza lecturas, comandos y el stream de eventos del panel. |
| `trazas` | Registra ejecuciones y entrega eventos SSE con cursor. |
| `whatsapp` | Comprueba la firma de Meta, recibe mensajes, coordina el flujo y envía respuestas. |

`app/main.py` compone las rutas, CORS y el ciclo de vida del transporte MCP. Los módulos consumen las interfaces públicas de otros módulos desde sus archivos `application.py`. Import Linter comprueba las capas, la dirección de dependencias y el aislamiento de las funciones declarativas MCP.

## Flujos de integración

- WhatsApp entrega un webhook firmado. La API valida la firma y encola el mensaje. El trabajador obtiene el contexto de la tienda, ejecuta ADK, aplica las reglas y guarda el resultado. Para Cloud Tasks, el trabajador también verifica OIDC.
- Una sesión de panel consulta `/api/panel` y puede escribir por `/api/panel/comandos`. La API también expone `/api/panel/eventos`. El frontend actual refresca el panel mediante polling.
- Un cliente MCP autorizado opera sobre la misma tienda y el mismo almacén. Una escritura MCP es visible en la siguiente actualización del panel. Los tokens de MCP y de panel tienen alcances independientes.

Consulta [agentes](agentes.md), [eventos](eventos.md), [cola](cola.md) y [despliegue](despliegue.md).

## Evidencia local de A7

Validación sobre `main` en `62799ba`, con almacén temporal, Uvicorn local y servicios externos simulados.

| Métrica del Plan A | Resultado |
|---|---|
| 1. Regresión del webhook y seguridad | Suite de backend verde. Incluye firmas de Meta, autorización y aislamiento por tienda. |
| 2. Fronteras y lint | Ruff verde y 13 contratos de Import Linter respetados. |
| 3. ACK antes del modelo | El webhook firmado respondió 200 en 2,4 ms con 400 ms de retraso simulado en la consulta. |
| 4. Trazas de ejecución | `curl -N` recibió inicio, paso de persistencia y fin. Las pruebas ADK cubren percepción, orquestación, validación y metadatos. |
| 5. Validación obligatoria | La prueba de omisión del validador falla de forma controlada y la prueba de webhook confirma que una propuesta descartada no se persiste. |
| 6. Registro de agentes | `test_registro_de_agentes` comprueba el contrato. |
| 7. CD y ejecución real | Pendiente de los probes, logs estructurados, CD de Cloud Run y validación con credenciales reales. |

La prueba local confirmó una sola venta persistida y revisó que el token de panel y la firma no aparecieran en los logs. El cierre de A7 requiere la evidencia de infraestructura de la métrica 7 y registrar el resultado en Engram.
