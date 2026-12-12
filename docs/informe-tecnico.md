# GemMype · Informe para entender, explicar y ganar el DevFest

> Estado al 10 de diciembre de 2026. Todo lo que aquí dice «verificado» se probó en el servicio publicado o en pruebas automáticas. Lo que dice «pendiente» o «propuesta» no está hecho.

---

## 1. La idea en una frase

**GemMype convierte los audios y fotos que el dueño de una bodega ya manda por WhatsApp en inventario, ventas, fiados y alertas, sin instalar nada ni aprender un sistema.**

Frase para el pitch:
> «Los ERP fracasan con las Mypes porque piden tiempo y capacitación. Nosotros no les pedimos nada nuevo: el dueño sigue usando WhatsApp, y la IA hace la administración por detrás.»

---

## 2. Qué funciona hoy (verificado)

| Pieza | Estado |
|---|---|
| WhatsApp real (Cloud API de Meta) recibe texto, audio y fotos y responde | ✅ Probado con tu celular |
| Gemini (`gemini-3.5-flash-lite`) entiende el mensaje y decide la acción con *Function Calling* | ✅ 0,8–2,2 s por mensaje de texto en las pruebas |
| Registra ventas, fiados, gastos, compras, abonos y productos nuevos | ✅ |
| Alta de la tienda por WhatsApp (rubro + nombre, carga catálogo del rubro) | ✅ |
| Boletas: pregunta con botones si es compra, gasto o venta | ✅ |
| Panel en vivo para el dueño (enlace personal) y para el jurado (todas las tiendas) | ✅ Desplegado, revisión `gemmype-00010` |
| Datos en Firestore, secretos en Secret Manager, servicio en Cloud Run (São Paulo) | ✅ |
| 5 tiendas en el panel: la tuya real + 4 simuladas marcadas como «simulada» | ✅ |
| Panel funciona con señal mala (muestra lo último visto y reconecta solo) | ✅ La caché de datos; ⚠️ el modo sin conexión completo (service worker) no se pudo probar en mi navegador |

---

## 3. Cómo funciona por dentro (para explicarlo en 30 segundos)

```
 Dueño (WhatsApp: audio, foto, texto)
        │
        ▼
 WhatsApp Cloud API ──firma verificada──▶  Cloud Run · FastAPI (Python)
                                                │
                     ┌──────────────────────────┼──────────────────────────┐
                     ▼                          ▼                          ▼
          Agente de percepción        Agente orquestador           Agente de negocio
          Gemini lee audio/foto       Gemini + Function Calling    valida y aplica en
          (boleta, cuaderno,          decide: venta, fiado,        Firestore (inventario,
          estante)                    gasto, consulta…             fiados, historial, alertas)
                                                │
                                                ▼
                                Respuesta por WhatsApp  +  Panel React en vivo
```

**Los tres agentes**
1. **Percepción multimodal:** Gemini recibe el audio o la foto tal cual (sin servicio aparte de transcripción) y extrae productos, cantidades, montos y personas.
2. **Orquestador:** Gemini elige *herramientas* (funciones) como `registrar_venta`, `registrar_fiado`, `crear_producto`. No inventa texto libre: llama funciones con argumentos.
3. **Lógica de negocio (validación):** el backend revisa cada llamada antes de tocar datos (producto existe, cantidad positiva, stock). Si algo es ambiguo, pregunta al dueño con botones en vez de adivinar.

Ese paso 3 es clave para el jurado: **la IA propone, el código valida.** Así un error del modelo no rompe el inventario.

---

## 4. ¿Cómo escala? (la pregunta que te harán)

**No se instala nada por tienda.** Hay un solo servicio en Cloud Run que atiende a todas.

| Problema típico | Cómo lo resuelve GemMype |
|---|---|
| «¿Hay que configurar cada bodega?» | No. El dueño escribe «hola», elige rubro y nombre. En dos mensajes ya está registrando ventas. |
| «¿Dónde viven los datos de cada una?» | Un documento por tienda en Firestore (`negocios/{número}`). Agregar tiendas no cambia el código. |
| «¿Y si llegan muchas a la vez?» | Cloud Run crea más instancias solo, según el tráfico, y baja a cero cuando no hay uso. |
| «¿Cómo ve cada dueño su información?» | Escribe **panel** y recibe un enlace personal. No hay usuario ni contraseña que recordar. |
| «¿Y el costo de la IA?» | Tope de 150 mensajes por tienda y día, registro cerrado por invitación y, si se abre, máximo de tiendas. Usamos el modelo *lite*, el más barato y rápido. |

Qué **no** decir: no tenemos pruebas de carga, así que no prometas «miles de tiendas». Di: *«La arquitectura es la misma para 5 que para 5 000: un servicio sin estado y un documento por tienda. Lo que falta para producción es medirlo.»*

---

## 5. Seguridad: cada persona solo ve lo suyo

| Riesgo | Protección |
|---|---|
| Alguien falsifica mensajes de WhatsApp | Cada llamada de Meta trae una firma (`X-Hub-Signature-256`) que verificamos con el *App Secret*. Sin firma válida, se rechaza. |
| Un dueño intenta ver otra tienda | Su enlace va firmado con un secreto del servidor y lleva **su** número adentro. El servidor ignora cualquier otro dato: solo carga la tienda del enlace. |
| Se filtra el enlace del dueño | Vence en 7 días, y escribiendo **panel nuevo** se invalida al instante. El enlace va en el fragmento `#` de la URL, que el navegador no manda al servidor ni queda en logs. |
| El jurado ve números de teléfono | El panel muestra los teléfonos enmascarados (`+51 9•• ••• 622`) y las tiendas con un id opaco, no con el número. |
| Adivinar el código del panel | Máximo 40 intentos fallidos por minuto; después, bloqueo. |
| Gasto descontrolado de Gemini | Cuota diaria por tienda, límite de 20 mensajes por minuto y registro cerrado por defecto. |
| Claves en el código | Todas en Secret Manager. El `.env` local no se sube a la imagen. |
| Duplicados (Meta reenvía) | Cada mensaje se procesa una sola vez por su id. |

Privacidad (Perú, Ley 29733): hay una política de privacidad pública con forma de pedir la eliminación de datos (`/privacidad.html`). Es un borrador hecho para la demo, no revisado por un abogado.

> La sección 9 resume lo que encontró la revisión de seguridad hecha por un agente independiente.

---

## 6. Encaje con los tres tracks del DevFest

| Track | Qué mostrar | Fuerza |
|---|---|---|
| **Agentes de IA y automatización** | El panel «Agentes en acción» muestra en vivo cada paso: entrada → percepción → *function calls* → Firestore. | ⭐⭐⭐ El más fuerte. Llévalo como track principal. |
| **IA multimodal** | Mandar en vivo un **audio** y una **foto de boleta o cuaderno**. | ⭐⭐⭐ Muy visual. |
| **IA local / edge** | El panel se instala en el navegador (service worker), abre sin conexión, muestra lo último visto y reconecta solo. | ⭐ Débil hoy: no hay IA corriendo en el dispositivo. Ver propuesta abajo. |

**Propuesta para reforzar edge (no hecha):** Gemma corriendo en el navegador o en el celular del dueño para clasificar el mensaje sin conexión (venta, gasto, fiado) y sincronizar con Gemini cuando vuelva la señal. Si no da tiempo de construirlo, preséntalo como **siguiente paso**, nunca como algo que ya funciona.

---

## 7. Guion de la demo (3 minutos)

| Tiempo | Qué haces | Qué dices |
|---|---|---|
| 0:00–0:25 | Foto de un cuaderno de bodega. | «Así lleva sus cuentas el 70 % de las bodegas: cuadernos y memoria. Los ERP no les sirven.» *(Verifica esa cifra con una fuente antes de usarla, o di «la mayoría».)* |
| 0:25–0:40 | Panel del jurado en pantalla grande: todas las tiendas. | «Esto es GemMype. Cada tarjeta es una bodega. Ninguna instaló nada.» |
| 0:40–1:20 | Desde tu celular, **audio**: «Vendí cinco leches y le fié dos arroces a la señora María». | Mientras llega: «No hay app. Es WhatsApp.» Cuando aparece: señala el panel de agentes, el inventario que baja y el fiado. |
| 1:20–1:50 | **Foto de una boleta**. GemMype pregunta con botones; eliges «Compra». | «Si duda, no adivina: pregunta. La IA propone y el código valida.» |
| 1:50–2:15 | Escribe **panel** y abre el enlace en el celular. | «Cada dueño tiene su panel con un mensaje. Solo ve lo suyo, y el enlace se puede revocar.» |
| 2:15–2:45 | Vuelve a la vista de todas las tiendas y a la tarjeta «Cómo escala». | «Un solo despliegue en Cloud Run para todas. Alta en dos mensajes. Costo controlado por tienda.» |
| 2:45–3:00 | Cierre. | «GemMype: el administrador silencioso de las Mypes, hecho con Gemini, Cloud Run y Firebase.» |

**Plan B obligatorio:** graba hoy un video de la demo completa funcionando. Si el WiFi del evento o Meta fallan, lo pones y sigues hablando.

---

## 8. Preguntas probables del jurado

- **«¿Qué pasa si Gemini se equivoca?»** — Cada acción pasa por validación en código; si hay ambigüedad pregunta; todo queda en un historial auditable exportable a CSV.
- **«¿Por qué WhatsApp y no una app?»** — Es donde ya está el dueño. Cero instalación y cero capacitación es la diferencia frente a un ERP.
- **«¿Cuánto cuesta por tienda?»** — Usamos el modelo más barato y un tope diario. No des un monto sin haberlo calculado con los precios actuales de Gemini y Cloud Run.
- **«¿Cómo ganarían dinero?»** — Propuesta: gratis hasta cierto número de mensajes, suscripción mensual baja para más uso y reportes para el contador. (Es una idea, no validada con clientes.)
- **«¿Y la privacidad?»** — Firma de Meta, enlaces firmados por tienda, teléfonos enmascarados, secretos en Secret Manager, política de privacidad con eliminación a pedido.

---

## 9. Revisión de seguridad independiente

Cómo se trabajó: un agente revisor (Sonnet 5.5) auditó el código **solo leyendo**, sin acceso a secretos. Dos agentes programadores (Sonnet 5.5) corrigieron en paralelo, uno el frontend y otro el backend. La arquitectura, la revisión de sus cambios y el despliegue quedaron a cargo del supervisor (Opus 5.5).

**Resultado: no hay fallos críticos ni altos de separación entre tiendas.** Lo verificado:
- El token de un dueño no sirve para otra tienda (el número va firmado).
- Un enlace revocado deja de funcionar.
- Sin la clave del equipo no se puede pedir otra tienda.
- La firma de Meta se revisa antes de leer el mensaje.
- No hay secretos en el código.
- El panel no inserta HTML de usuarios, así que no es vulnerable a XSS.
- Si alguien intenta «inyectar instrucciones» a Gemini, solo afecta a su propia tienda.

**Corregido después de la revisión:**

| Hallazgo | Corrección |
|---|---|
| Librerías del panel cargadas desde CDN de terceros | Ahora se sirven desde nuestro propio servidor y el panel tiene una CSP estricta (solo scripts propios). Además, el panel abre sin conexión: esto suma al track edge. |
| Un atacante podía bloquear el panel a todos con 40 intentos | Ahora se valida primero (quien tiene la clave nunca queda bloqueado) y los fallos se cuentan por IP. |
| `/api/mensaje` venía encendido por defecto | Ahora viene apagado y solo se enciende en local. |
| En un navegador compartido, la caché podía mostrar un instante la tienda anterior | Ahora la caché va separada por credencial y se borra al salir o cambiar de enlace. |
| Un texto con «ñ» en la clave daba error 500 | Corregido: ahora responde 401. |
| Un botón viejo de «Sí, reiniciar» podía borrar los datos | Ahora el reinicio caduca a los 5 minutos de pedirlo. |
| El nombre quedaba como «Se llama CoffePe» | El alta ahora limpia «se llama», «mi negocio es», etc. |
| Faltaban cabeceras de seguridad | Se añadieron `nosniff`, `no-referrer` y `DENY` para el enmarcado. |

**Riesgo aceptado para la demo:** la clave del equipo (`PANEL_CLAVE`) es una sola y ve todas las tiendas. Úsala solo con datos de demostración y **cámbiala después del evento**. En producción se reemplaza por Firebase Auth con un usuario por persona.

---

## 10. Antes del pitch (lista de control)

- [ ] **Token permanente de WhatsApp** (usuario del sistema en Meta Business). El temporal dura 24 h: si vence en pleno pitch, GemMype no responde. **Es el riesgo número 1.**
- [ ] Grabar el video de respaldo de la demo.
- [ ] Probar en tu celular: audio, foto de boleta, **panel**, **panel nuevo**.
- [ ] Corregir el nombre de tu tienda (quedó «Se llama CoffePe»). Escribe `/reiniciar`, confirma en menos de 5 minutos y vuelve a hacer el alta. El alta nueva ya limpia el «se llama». Ojo: esto borra las ventas de prueba de tu tienda.
- [ ] Para correr el simulador local (`index.html`), añade `ENABLE_DEMO_API=1` a tu `backend/.env`.
- [ ] Después del evento: cambiar `PANEL_CLAVE` y borrar las tiendas simuladas (`py seed_demo.py --borrar --confirmar`, con `GEMMYPE_STORE=firestore`).
- [ ] Tener el código del panel del jurado a mano (está en `backend/.env`, `PANEL_CLAVE`). No lo muestres en pantalla.
- [ ] Decidir si abres el registro para que el jurado escriba desde su celular (`REGISTRO_ABIERTO=1`). Recomendación: no; mejor agrega sus números a la lista permitida si lo piden.
- [ ] Revisar que la cuenta de facturación siga vinculada a `proyect-mype` el día del evento.

---

## 11. Stack (todo Google, como exige el reto)

| Capa | Tecnología |
|---|---|
| IA | Gemini API (`gemini-3.5-flash-lite`) vía Google AI Studio, Function Calling, entrada multimodal |
| Backend | Python + FastAPI en **Cloud Run** (`southamerica-east1`) |
| Datos | **Firestore** (Firebase), un documento por tienda |
| Secretos | Secret Manager |
| Frontend | **React** (panel en vivo), con caché local para mala señal |
| Canal | WhatsApp Cloud API (Meta) |
