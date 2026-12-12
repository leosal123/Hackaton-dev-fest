# Orquestación ADK (A4)

El puerto `agentes.application.consultar_gemini` conserva el contrato HTTP. Usa `SequentialAgent` con percepción multimodal (solo si hay un adjunto), orquestador de herramientas y validador determinista. Cada invocación crea una sesión en memoria independiente. Las herramientas registran propuestas en estado de sesión; no importan ni ejecutan servicios de escritura. Solo el resultado emitido por el validador puede salir del pipeline. La lógica de validación comercial se conserva en `domain/validacion.py`.

El flujo limita cada ejecución a seis llamadas al modelo, 50 propuestas y 60 segundos. Los modelos se configuran por separado. Para desarrollo, `GEMINI_API_KEY` y `GOOGLE_GENAI_USE_VERTEXAI=FALSE`. Para Vertex AI, `GOOGLE_GENAI_USE_VERTEXAI=TRUE`, proyecto, ubicación y credenciales de aplicación predeterminadas (ADC). En Cloud Run usar cuenta de servicio, sin exportar claves. Confirmar disponibilidad regional de ambos modelos antes de desplegar. `/api/salud` indica configuración, no una llamada exitosa al proveedor.

La versión ADK está fijada en `1.26.0` para usar las APIs de agentes y herramientas previstas por el plan. `uv.lock` debe regenerarse y validarse con `uv sync`.

Las trazas por tienda usan el identificador público de acceso, nunca el teléfono, y el puerto existente. Los callbacks agregan duración y tokens reportados por el proveedor por etapa; los pasos deterministas no informan tokens. El total acumula únicamente valores reportados. Si falta el secreto de panel, no se publica una traza por tienda. Si falla el repositorio de trazas, se registra el error y no se reintenta una operación comercial por ese motivo. La persistencia mide la transacción de operaciones, no la entrega de WhatsApp; una consulta o confirmación pendiente no guarda operaciones comerciales en esta etapa.

La demo no publica trazas de una tienda real. Onboarding y comandos sin IA no pasan por este pipeline. El transporte asíncrono y el endpoint SSE quedan para A5; infraestructura y comprobación real de Vertex AI para A6.

## Verificación

Desde `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run lint-imports`. Las pruebas del agente usan un modelo falso y ejecutan el runner real sin red. Comprobar después en un entorno autorizado con credenciales reales texto, audio, imagen y una propuesta inválida. No cerrar A4 sin revisar los resultados.
