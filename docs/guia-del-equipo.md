# GemMype · Informe para el equipo

Para leer en 10 minutos y poder explicarlo con tus palabras. Todo lo que dice «funciona» está probado en producción; lo que no está probado se marca como **pendiente** o **propuesta**.

---

## 1. La idea en 30 segundos

Las bodegas, ferreterías y botica de barrio llevan su negocio en cuadernos, notas sueltas y audios. Los sistemas de gestión fracasan con ellas porque exigen aprender una herramienta nueva.

**GemMype no pide aprender nada: el dueño le escribe a WhatsApp, como ya hace todos los días.** Manda un audio («vendí 3 cajas de leche y le fié arroz a la señora María») o la foto de una boleta, y GemMype lo convierte en ventas, gastos, fiados e inventario. El dueño ve todo en un panel web.

Frase para recordar: **«La IA propone, el código valida.»** Gemini interpreta el mensaje, pero lo que se guarda pasa por reglas propias (stock, precios, montos). La IA nunca escribe directo en la base de datos.

## 2. Cómo funciona (el recorrido de un mensaje)

1. El dueño escribe o manda audio/foto por **WhatsApp**.
2. Meta avisa a nuestro servidor (**Cloud Run**, Python/FastAPI). Se comprueba la firma de Meta antes de leer nada.
3. **Gemini** (multimodal) entiende el texto, el audio o la imagen y decide qué acción ejecutar (Function Calling): venta, gasto, fiado, consulta de inventario.
4. El código **valida** (¿hay stock? ¿el monto es coherente?). Si hay duda real, pregunta con botones en WhatsApp.
5. Se guarda en **Firestore**, un documento por tienda.
6. El **panel React** lo muestra casi en vivo (se refresca cada 2,5 segundos).

## 3. Nuestra ventaja (qué nos distingue)

| Ventaja | Por qué importa ante el jurado |
|---|---|
| **Cero fricción:** funciona en WhatsApp, sin instalar nada | Ataca la causa real por la que fallan los ERP en las Mypes |
| **Multimodal de verdad:** voz, foto de boleta, cuaderno y texto | Encaja directo en el track de IA multimodal |
| **Agentes con herramientas** (Function Calling) que deciden qué ejecutar | Encaja en el track de agentes y automatización |
| **Un solo despliegue atiende a todas las tiendas** | Es el argumento de escalabilidad (sección 5) |
| **Todo en el stack de Google:** Gemini, Cloud Run, Firestore, Secret Manager, React | Cumple el stack pedido por la hackatón |
| **Seguridad por tienda:** cada dueño ve solo lo suyo | Muestra madurez técnica, no solo una demo bonita |
| **Panel que muestra a los agentes trabajando** | La parte más visual y fácil de entender en 3 minutos |

## 4. Qué hay que cuidar (reglas del equipo)

**En el código y la nube**
- **Nunca** pegar claves, tokens ni el código del panel en el chat, en capturas, en documentos compartidos ni en el repositorio. Viven en `backend/.env` (local) y en Secret Manager (nube).
- **No mostrar el panel general en pantalla con el código visible.** Quien tenga el código o un enlace de dueño ve esos datos.
- **No abrir el registro** (`REGISTRO_ABIERTO`) sin hablarlo: cualquiera podría registrarse y gastar la cuota de Gemini. Ahora solo entran los números autorizados.
- **Tope de uso:** 150 mensajes al día por tienda y máximo 50 tiendas, para que un abuso no genere un cobro grande.
- **No tocar Cloud Run, Secret Manager ni Meta sin avisar al equipo:** un cambio de facturación ya apagó el servicio una vez.

**Antes y durante la demo**
- El **token de WhatsApp es temporal (24 h)**. Si vence en pleno pitch, GemMype recibe pero **no responde**. Es el riesgo número 1. Hay que pasar a un token permanente de usuario del sistema y tener un **video de respaldo**.
- El número de prueba de Meta solo envía a **5 destinatarios verificados**. Verificar a todo el equipo con anticipación.
- Probar el flujo completo **desde el celular** el día anterior: texto, audio, foto de boleta y la palabra «panel».
- Las tiendas simuladas muestran ventas de «hoy» en cero si sus datos son de ayer: **recargarlas la mañana de la demo** (`seed_demo`).
- Usar `/panel.html`, **no** el simulador de la página principal: el simulador no se actualiza con WhatsApp real.
- Tener internet de respaldo (datos del celular) y el panel ya abierto en otra pestaña.

**Lo que NO debemos prometer** (el jurado puede pedir verlo)
- «Funciona sin internet»: el panel muestra lo último que vio, pero **no se puede registrar nada sin conexión**.
- «IA local / edge corriendo en el dispositivo»: hoy **no existe**. Decir «propuesta de siguiente paso» (Gemma en el navegador).
- «Atiende miles de tiendas»: **no está probado con carga**. Decir lo que sí es cierto (sección 5).

## 5. Escalabilidad (lo que el jurado más va a valorar)

**Lo que ya está resuelto y podemos defender**
- **Un solo servicio atiende a todos.** No se instala nada tienda por tienda. Cloud Run sube y baja instancias solo según el tráfico.
- **Una tienda = un documento en Firestore.** Agregar la tienda número 1 000 no cambia el sistema; es otro documento.
- **Alta por WhatsApp en dos mensajes:** el dueño escribe «hola», elige su rubro y su nombre. GemMype carga el catálogo de su rubro. Sin técnico, sin instalación.
- **Un solo número de WhatsApp para todos:** cada tienda se identifica por quién escribe.
- **Aislamiento entre tiendas:** el enlace del dueño va firmado con el número de su tienda; no sirve para ver otra. Se puede revocar escribiendo «panel nuevo».
- **El costo crece con el uso**, no con el número de tiendas inactivas (Cloud Run puede escalar a cero).
- **Protección de costo:** tope diario por tienda, límite de mensajes por minuto, registro cerrado por defecto.

**Cómo explicarlo (guion corto)**
> «Cada tienda es un documento. Un dueño nuevo se da de alta escribiendo "hola" a WhatsApp. Un solo despliegue en Cloud Run atiende a todas, y escala solo. No instalamos nada tienda por tienda.»

**Límites honestos (decirlos antes de que los pregunten)**
- **No hicimos pruebas de carga.** La escalabilidad es de diseño, no medida con miles de usuarios.
- El **límite por minuto está en la memoria de cada instancia**: con varias instancias no es global. En producción iría en una base compartida.
- El **panel general lee todas las tiendas** para armar la lista. Con pocas tiendas no se nota; con miles haría falta paginar y guardar totales ya calculados.
- Hoy usamos el **número de prueba de Meta** (5 destinatarios). Para tiendas reales hace falta un **número propio y verificación del negocio**, que toma días.
- El acceso del equipo es **una sola clave compartida**. En producción se reemplaza por Firebase Auth, una cuenta por persona.

## 6. Qué mejorar (priorizado)

**Antes de la presentación (alto impacto, poco riesgo)**
1. **Token permanente de WhatsApp** (usuario del sistema en Meta Business). Quita el riesgo número 1.
2. **Video de respaldo** de 2 minutos con el flujo completo.
3. **Rehacer el alta de la tienda real** (`/reiniciar`): hoy se llama «Se llama CoffePe».
4. **Recargar las tiendas simuladas** la mañana de la demo.
5. **Instancia mínima en Cloud Run** durante la demo para evitar el arranque en frío (cuesta poco y evita 3–5 segundos de espera).
6. **Ensayar el guion de 3 minutos** al menos dos veces con cronómetro.

**Si hay tiempo (suman puntos)**
7. **Alertas proactivas por WhatsApp:** cuando un producto baja de su mínimo, GemMype avisa sin que pregunten. Es lo más vistoso y lo más fácil.
8. **Análisis de rentabilidad:** responder «¿qué me deja más ganancia?» y un resumen diario con margen por producto.
9. **Modo sin conexión con Gemma en el navegador:** registrar ventas sin internet y sincronizar después. Haría real el track de IA local/edge. Es lo más arriesgado: el modelo pesa cientos de MB. Debe tener plan B.

**Para la historia de escalabilidad (después del evento, o solo como hoja de ruta)**
10. Cola de procesamiento (Cloud Tasks o Pub/Sub) en lugar de procesar dentro de la petición del webhook.
11. Límites de uso en base compartida, no en memoria.
12. Panel general paginado con totales precalculados.
13. Firebase Auth para equipo y dueños.
14. Pruebas de carga y alertas de presupuesto en Google Cloud.

## 7. Qué puede aportar cada uno (propuesta de roles)

Ajusten según lo que cada quien domine; esto es un punto de partida para 4 personas.

| Rol | Responsabilidad | Entregable |
|---|---|---|
| **Líder técnico / arquitectura** | Cloud Run, Firestore, Meta, tokens, seguridad | Token permanente, servicio estable el día de la demo |
| **Frontend / panel** | Mejorar el panel React, la vista del jurado, el diseño | Panel pulido y probado en celular y pantalla grande |
| **IA y negocio** | Probar audios, fotos y cuadernos reales; mejorar los textos de los agentes; alertas y rentabilidad | Casos de prueba y mejoras de prompt |
| **Pitch y demo** | Guion de 3 minutos, video de respaldo, diapositivas, respuestas al jurado | Video + guion ensayado + 5 preguntas respondidas |

Todos: **verificar su número en Meta** y **probar el flujo desde su celular**.

## 8. Guion de demo (3 minutos)

1. **Problema (20 s):** «Los dueños de bodegas llevan todo en cuadernos y audios.»
2. **Mensaje real (40 s):** un integrante escribe a WhatsApp: «vendí 3 cajas de leche y le fié arroz a la señora María».
3. **Panel en vivo (40 s):** el panel se actualiza y se ven los agentes trabajando.
4. **Foto de boleta (30 s):** GemMype pregunta si es compra, gasto o venta con botones.
5. **Escala (30 s):** vista de todas las tiendas: «un solo despliegue, cada tienda aislada».
6. **Cierre (20 s):** stack 100 % Google, qué sigue (alertas, rentabilidad, IA local).

## 9. Preguntas probables del jurado

- **¿Cómo escala?** Una tienda es un documento, un despliegue atiende a todas, Cloud Run escala solo. No hicimos pruebas de carga y lo decimos.
- **¿Qué pasa si Gemini se equivoca?** La IA solo propone; el código valida y pregunta cuando hay duda. Nada se guarda sin pasar por reglas.
- **¿Y la privacidad de cada tienda?** Enlaces firmados por tienda, números enmascarados, aislamiento por documento y política de privacidad pública.
- **¿Qué costo tiene?** Cloud Run y Firestore tienen capa gratuita; hay tope por tienda para controlar Gemini. El costo exacto de WhatsApp lo da Meta y no lo medimos.
- **¿Funciona sin internet?** El panel muestra lo último visto; registrar requiere conexión. La versión local con Gemma es el siguiente paso.
- **¿Por qué WhatsApp y no una app?** Porque el dueño ya la usa; no hay que enseñarle nada.

## 10. Estado actual (verificado)

- WhatsApp real conectado: texto, audio y foto llegan y se procesan.
- Respuestas por WhatsApp funcionando (mientras el token temporal esté vigente).
- Panel en vivo (dueño y equipo), 4 tiendas simuladas y 1 real en Firestore.
- Seguridad revisada por un agente independiente; correcciones desplegadas.
- Modelo actual: `gemini-3.5-flash-lite` (rápido; puede leer peor la letra manuscrita que `gemini-3.5-flash`).
- **Pendiente:** token permanente, prueba con los 3 integrantes, video de respaldo, track edge real.
