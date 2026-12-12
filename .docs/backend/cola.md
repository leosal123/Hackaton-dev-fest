# Cola de mensajes WhatsApp (A5)

El webhook verifica HMAC sobre el cuerpo crudo. Valida los mensajes y entrega cada uno al puerto `Cola.encolar`. Solo confirma HTTP 200 después de aceptar el lote. Si la cola no está disponible, devuelve 503 para que Meta pueda reintentar.

- `InlineCola`: usa `BackgroundTasks`, por petición, únicamente en desarrollo local. La respuesta ASGI termina antes de procesar el mensaje; TestClient espera las tareas de fondo. No es durable. El trabajador conserva el control de duplicados de negocio.
- `CloudTasksCola`: crea tareas HTTP con nombre derivado del SHA-256 del id de mensaje. `ALREADY_EXISTS` es una aceptación idempotente. El SDK tiene un timeout de 4 s y no hace reintentos internos. En Cloud Run no se permite el modo inline.
- El endpoint `/internal/tareas/procesar` está deshabilitado en inline. Verifica firma, emisor, audiencia, vencimiento (SDK), email y email verificado del token OIDC de una cuenta de servicio configurada. No confía en headers `X-CloudTasks-*` como prueba de identidad.

## Configuración

`GEMMYPE_COLA=cloudtasks`, `GOOGLE_CLOUD_PROJECT`, `CLOUD_TASKS_LOCATION`, `CLOUD_TASKS_QUEUE`, `CLOUD_TASKS_SERVICE_URL` (URL HTTPS base del servicio), `CLOUD_TASKS_SERVICE_ACCOUNT`. Usar la identidad dedicada acordada por el equipo. No incluir claves JSON. El encolador requiere permiso de creación de tareas y `iam.serviceAccounts.actAs` sobre la identidad OIDC; el agente de servicio de Cloud Tasks debe poder generar el token. Aprovisionamiento, IAM y smoke test real corresponden a A6/Plan D.

## Garantías y límites

Cloud Tasks puede entregar tareas más de una vez y fuera de orden. Para mensajes comerciales y sus confirmaciones, se registra la admisión y se consume la cuota una sola vez. Los movimientos, el estado pendiente de confirmación y la marca de mensaje completado se guardan en la misma transacción. Ante una excepción, el worker devuelve HTTP 503. Si el guardado ya fue confirmado, la siguiente entrega no vuelve a aplicar la operación. El envío de la respuesta de WhatsApp ocurre después del guardado y puede fallar de forma independiente.

Se conservan las últimas 200 marcas de mensajes completados por tienda. Las admisiones interrumpidas pueden retomarse durante siete días. El modo inline conserva el aviso de error y permite recuperar una reentrega del mismo identificador. La latencia de Cloud Tasks real depende de la red.

## Pruebas

`uv run pytest tests/test_cola.py tests/test_sse.py -v`. El test ASGI de ACK verifica el envío de la respuesta antes de un trabajador lento. Las pruebas de OIDC usan claims simulados; verificar además la entrega real desde GCP en A6. Las credenciales reales no son necesarias para ejecutar pytest.
