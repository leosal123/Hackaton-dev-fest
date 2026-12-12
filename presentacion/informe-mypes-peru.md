# Las MYPE en el Perú: qué aporta GemMype

Investigación documental para el DevFest · 12 de diciembre de 2026

## Conclusión

GemMype aborda un problema acotado: mantener al día los registros de un pequeño comercio mientras el dueño atiende el mostrador. Recibe texto, audio o fotos por WhatsApp y usa Gemini para convertir el mensaje en una propuesta de operación. El backend valida esa propuesta y, cuando corresponde, registra la venta, compra, gasto, fiado o abono. El dueño puede revisar lo registrado en un panel. La oportunidad es facilitar el registro cotidiano; el ahorro de tiempo y la mejora en inventario aún necesitan medirse.

## 1. Estado de las MYPE en el Perú

Aquí **MYPE** significa micro y pequeña empresa; **MIPYME** suma a las medianas. Se indica cuándo la fuente mide empresas, ventas o empleo: son universos distintos.

- **Tamaño y evolución.** En 2024 operaron **2 331 173 MIPYME formales**, el **99,3 % de todas las empresas formales** del Perú. El segmento creció **1,6 %** frente a 2023. Generó **S/ 389 819 millones** en ventas, el **22,7 % del valor total vendido por el sector formal**. El peso en número de empresas no se traduce en una participación equivalente en ventas. [1]
- **Peso de las micro y pequeñas en el empleo.** En la misma publicación, las microempresas concentraron el **71,1 % del empleo privado nacional** y las pequeñas el **15,3 %**, frente al **2,6 %** de las medianas. Estas participaciones de empleo no son un conteo de empresas ni corresponden necesariamente al mismo universo formal de la cifra anterior. [1]
- **Informalidad y territorio.** La EPEN del INEI para 2025 muestra que el empleo informal tuvo pesos distintos según la ciudad: **82,3 % en Juliaca**, frente a **54,8 % en Lima Metropolitana y Callao**. Se refiere a **personas ocupadas con empleo informal**, no a la proporción de MYPE informales. El total empresarial formal de PRODUCE deja fuera a los negocios informales y no debe usarse como estimación de todos los comercios ni del mercado alcanzable por GemMype. [2]
- **Digitalización y financiamiento.** PRODUCE describe una adopción gradual de billeteras digitales, comercio electrónico e IA y señala que el acceso a financiamiento sigue siendo un desafío. En 2026, la agenda presentada por Perú en APEC incluyó capacidades tecnológicas, adopción responsable de IA, formalización y financiamiento. Eso da contexto al proyecto; no demuestra que sus usuarios adopten WhatsApp para llevar las cuentas ni que usar GemMype les permita obtener crédito. [1, 3]

**Segmento inicial.** Bodegas, ferreterías y otros comercios pequeños que ya pueden usar WhatsApp y manejan productos, existencias o fiados. El punto de partida es probar si pueden mantener sus registros al día sin tener que abrir un formulario para cada operación. La frecuencia de registros dispersos, el uso de libretas y la conveniencia de dictar un audio son supuestos de producto que conviene contrastar directamente con dueños; no se les atribuye un porcentaje nacional.

## 2. Qué resuelve el proyecto

- **Ventas y compras:** la tienda registra lo vendido y la mercadería ingresada. Los movimientos quedan ligados al catálogo y actualizan la existencia. Sirve para revisar qué ocurrió sin buscar mensajes antiguos.
- **Stock:** se pueden consultar existencias, revisar productos con stock bajo en el panel y ajustar el inventario a partir de un conteo. La información puede orientar la reposición, pero su exactitud depende de que se registren los movimientos y se contraste con el conteo físico.
- **Fiados y abonos:** deja un saldo por cliente y permite revisar pendientes después de un pago. GemMype lleva el registro; no procesa préstamos, evalúa solvencia ni garantiza cobros.
- **Gastos y seguimiento:** separa los gastos de otros movimientos. El panel por tienda reúne inventario, historial e indicadores para revisar la actividad. Es un apoyo de gestión, no un sistema de contabilidad ni un cálculo completo del margen neto o de impuestos.
- **Entrada por WhatsApp:** el dueño escribe, dicta o envía una foto sin instalar otra aplicación de registro. Puede solicitar su panel desde el chat. La disponibilidad del canal y su utilidad para cada tienda se deben comprobar en el piloto.

La [documentación técnica](../docs/informe-tecnico.md) describe pruebas del prototipo con WhatsApp y Gemini, así como datos simulados para la demo. La [extensión MCP](../.docs/mcp/servidor.md) permite que un cliente compatible use herramientas acotadas a una tienda; es una opción adicional, no un requisito para la bodega.

## 3. Cómo ayuda Gemini y cómo se conecta

**Flujo:** WhatsApp → backend FastAPI → Gemini API → validación de GemMype → almacenamiento → confirmación por WhatsApp y consulta en el panel.

1. **Entrada multimodal.** El backend recibe el mensaje, verifica la firma del webhook de Meta y envía a Gemini el texto o adjunto junto al contexto pertinente del negocio. En la implementación actual, ese contexto incluye el catálogo y los fiados pendientes. Audio y fotos permiten capturar información que un formulario obligaría a volver a teclear. [4, 5]
2. **Llamadas estructuradas.** Con *Function Calling*, el backend declara funciones como `registrar_venta` o `registrar_fiado`. Gemini propone nombres de funciones y argumentos; un solo mensaje puede generar más de una propuesta. Por ejemplo, «vendí dos leches y le fié un arroz a Rosa» puede generar una venta y un fiado, siempre que los productos estén identificados. El ejemplo de la presentación es simulado. [4, 6]
3. **Reglas fuera del modelo.** El backend filtra herramientas desconocidas y comprueba, según la operación, productos, cantidades y montos antes de aplicar cambios. Cuando la clasificación de una boleta requiere aclaración, puede preguntar si fue compra, gasto o venta. Las reglas reducen errores, pero un dato equivocado que parezca válido todavía puede necesitar corrección. [6]
4. **Configuración para el equipo.** Crear una clave de Gemini API en Google AI Studio y configurar `GEMINI_API_KEY` en el backend: mediante `backend/.env` en local y Secret Manager en Cloud Run. `GEMINI_MODEL` permite seleccionar el modelo; ver [configuración de ejemplo](../backend/.env.example) y el [README del proyecto](../README.md) para el despliegue. La clave no se pone en el HTML y la tienda no necesita una cuenta ni una clave de Gemini. Esta presentación funciona con datos de ejemplo y no usa el backend.

El aporte de Gemini es interpretar mensajes y adjuntos variables y convertirlos en propuestas estructuradas. El aporte propio de GemMype es el catálogo y las reglas por tienda, el proceso de aclaración y el historial consultable. No se ofrece registro sin internet, facturación electrónica, cumplimiento automático ante SUNAT ni precisión garantizada. En un piloto conviene minimizar los datos de clientes y boletas que se envían al proveedor, informar qué se procesa y con qué finalidad, y acordar reglas de acceso y retención.

## 4. Aporte esperado y cómo comprobarlo

Para el dueño, el valor potencial es dedicar menos pasos a registrar y encontrar las cuentas con mayor facilidad. Para la tienda, tener un historial consistente puede ayudar a decidir qué reponer, qué fiado revisar y qué gasto se repite. A nivel del sector, la apuesta es ofrecer una primera herramienta de gestión sin exigir que el negocio adopte de entrada un sistema más complejo. Son hipótesis de impacto, no resultados medidos.

**Piloto propuesto:** observar una semana del método habitual y luego probar GemMype durante cuatro semanas en 8–12 tiendas voluntarias de dos zonas con distinta conectividad. Mantener el mismo criterio de revisión en ambos periodos, validar una muestra con el dueño y comparar por rubro y modalidad de entrada. Una muestra así sirve para aprender, no para extrapolar a todo el país.

- **Tiempo por movimiento válido:** mediana desde el inicio del registro hasta la confirmación, incluidas las aclaraciones. Compararla con la línea base.
- **Exactitud:** proporción de operaciones revisadas que requieren corrección y diferencia entre stock registrado y conteo físico de un conjunto fijo de productos. Separar texto, audio y foto.
- **Uso sostenido:** tiendas que siguen registrando semanalmente; anotar los motivos de abandono y las fallas por conexión o capturas ilegibles.
- **Costo de operación:** Gemini, mensajería e infraestructura, más tiempo de soporte, por tienda activa. Contrastar el costo y la carga de correcciones con el beneficio observado antes de escalar.

## Fuentes

1. PRODUCE, [*Las Mipyme en Cifras 2024*](https://www.producempresarial.pe/las-mipyme-en-cifras-2024/) y [nota oficial de resultados, publicada el 28 de noviembre de 2025](https://www.gob.pe/institucion/produce/noticias/1299194). Las cifras empresariales corresponden a **2024**, no al año de publicación.
2. INEI, EPEN, [*Población ocupada aumentó 1,5 % en el año 2025 a nivel nacional*](https://www.gob.pe/institucion/inei/noticias/1353666), publicada el 15 de febrero de 2026. Para la comparación territorial se usa el dato anual de 2025, no el del cuarto trimestre.
3. PRODUCE, [*APEC: PRODUCE impulsa nuevas oportunidades para las MIPYME peruanas*](https://www.gob.pe/institucion/produce/noticias/1440709), publicada el 7 de setiembre de 2026.
4. Google AI, [*Function calling with the Gemini API*](https://ai.google.dev/gemini-api/docs/function-calling).
5. Google AI, documentación de [audio](https://ai.google.dev/gemini-api/docs/audio) y [análisis de imágenes](https://ai.google.dev/gemini-api/docs/image-understanding).
6. GemMype, [integración y validación de llamadas](../backend/app/modules/agentes/application.py), [flujo de WhatsApp](../backend/app/modules/whatsapp/application.py) y [reglas de negocio](../backend/app/modules/negocio/).
