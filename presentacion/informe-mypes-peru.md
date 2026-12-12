# Las MYPE en el Perú: qué aporta GemMype

Investigación documental para el DevFest · 12 de diciembre de 2026

Estado técnico contrastado con [`main` en `b9e5353`](https://github.com/leosal123/Hackaton-dev-fest/commit/b9e535320cc5ca86c0d5444b935c9661179273cd).

## Conclusión

La limitación tecnológica que GemMype puede atacar no es la ausencia de un teléfono. Al cierre de 2025, el **95,4 % de los hogares** tenía un smartphone; en el área rural, el **85 %**. [7] Lo que sí está medido es otra cosa: en el primer trimestre de 2025 solo el **8,2 % de los hogares rurales** tenía una computadora y solo el **20,5 %** tenía internet en el hogar. [8] Además, la encuesta empresarial de TIC no observa a la microempresa: en 2022 cubrió **94 743 empresas con ventas mayores a 150 UIT (S/ 690 000)**, el umbral legal que separa a la microempresa de la pequeña. [9]

GemMype usa el celular y WhatsApp para registrar ventas, compras, stock, gastos y fiados, sin pedir una computadora ni un programa nuevo. No cierra la brecha de conexión rural ni reemplaza la facturación electrónica. El ahorro de tiempo y la exactitud del inventario siguen sin medirse.

## 1. Estado de las MYPE en el Perú

Aquí **MYPE** significa micro y pequeña empresa; **MIPYME** suma a las medianas. Se indica cuándo la fuente mide empresas, ventas o empleo: son universos distintos.

- **Tamaño y evolución.** En 2024 operaron **2 331 173 MIPYME formales**, el **99,3 % de todas las empresas formales** del Perú. El segmento creció **1,6 %** frente a 2023. Generó **S/ 389 819 millones** en ventas, el **22,7 % del valor total vendido por el sector formal**. El peso en número de empresas no se traduce en una participación equivalente en ventas. [1]
- **Peso de las micro y pequeñas en el empleo.** En la misma publicación, las microempresas concentraron el **71,1 % del empleo privado nacional** y las pequeñas el **15,3 %**, frente al **2,6 %** de las medianas. Estas participaciones de empleo no son un conteo de empresas ni corresponden necesariamente al mismo universo formal de la cifra anterior. [1]
- **Informalidad y territorio.** La EPEN del INEI para 2025 muestra que el empleo informal tuvo pesos distintos según la ciudad: **82,3 % en Juliaca**, frente a **54,8 % en Lima Metropolitana y Callao**. Se refiere a **personas ocupadas con empleo informal**, no a la proporción de MYPE informales. El total empresarial formal de PRODUCE deja fuera a los negocios informales y no debe usarse como estimación de todos los comercios ni del mercado alcanzable por GemMype. [2]
## 2. La brecha tecnológica, indicador por indicador

Cada fila usa su propio universo. Un porcentaje de hogares no describe a las empresas, y un porcentaje de pequeñas empresas con ventas superiores a 150 UIT no describe a una bodega.

| Indicador | Cifra | A quién mide | Lectura para GemMype |
|---|---:|---|---|
| Smartphone en el hogar, cierre de 2025 | 95,4 % nacional; 99,2 % en Lima Metropolitana; 96,5 % en otras áreas urbanas; 85 % rural; 74,3 % en el nivel socioeconómico DE | Hogares, ERESTEL [7] | El canal móvil ya existe para 95 de cada 100 hogares. En el nivel DE quedan **25,7 puntos** sin smartphone: esas familias no pueden usar el producto. |
| Internet en el hogar, I trimestre de 2025 | 58,9 % nacional; 80,3 % en Lima Metropolitana; 20,5 % rural | Hogares, ENAHO [8] | Tener celular no garantiza conexión. El indicador no mide por separado la disponibilidad de datos móviles en cada comercio. |
| Computadora en el hogar, I trimestre de 2025 | 36,8 % nacional; 55,0 % en Lima Metropolitana; 8,2 % rural | Hogares, ENAHO [8] | Un programa que exija computadora deja fuera al 91,8 % de los hogares rurales. |
| Uso principal de internet, cierre de 2025 | 96 % redes sociales y mensajería instantánea; 82,5 % llamadas por aplicaciones, entre ellas WhatsApp | Internautas encuestados, ERESTEL [10] | El hábito digital medido es el chat y la llamada por aplicación, no aprender un sistema. El indicador es de personas, no de comercios. |
| Universo de la encuesta TIC empresarial, ejercicio 2022 | 94 743 empresas con ventas mayores a S/ 690 000 | Pequeña, mediana y gran empresa; excluye a la microempresa [9] | Esta fuente describe a quienes superan el tope de ventas de la microempresa. Una bodega por debajo de 150 UIT no está en ese 96 % de internet empresarial. |
| Pequeña empresa: computadora, internet, web y sistema de gestión, 2022 | 96,8 %; 96,0 %; 31,5 %; 59,3 % | Pequeña empresa dentro de esas 94 743 [9] | Donde la encuesta sí entra, el acceso ya es alto. La ausencia relativa está en la web y en el sistema: **40,7 % de esas pequeñas no tenía un sistema de gestión**. |
| Módulo de compras e inventarios, 2022 | 31,9 % de las empresas que ya tenían un sistema de gestión; el 77,7 % de ese mismo grupo tenía módulo contable-tributario | Empresas con sistema, todos los segmentos encuestados [9] | Entre quienes ya se digitalizaron, el inventario es menos frecuente que la contabilidad. No hay un cruce publicado solo para la pequeña empresa. |
| Capacitación TIC del personal, 2022 | 21,7 % capacitó; 78,3 % no capacitó | Las 94 743 empresas [9] | Incluso por encima del umbral micro, la capacitación en TIC es minoritaria. Es una fricción de adopción, no una medición de bodegas. |

La nota de PRODUCE sobre billeteras digitales, comercio electrónico e IA no trae esas proporciones. [1] La agenda de APEC 2026 menciona adopción de IA y formalización, pero no mide si un comercio usa WhatsApp para sus cuentas. [3]

**Dónde encaja el primer usuario.** Comercios con productos, stock o fiados cuyo dueño ya tiene smartphone y conexión. El 74,3 % de hogares del nivel DE con smartphone y el 20,5 % de hogares rurales con internet en casa sirven para identificar barreras que conviene medir; no cuantifican cuántos comercios pueden usar GemMype. [7, 8] Las fuentes citadas tampoco indican cuántas bodegas llevan cuentas en una libreta: el piloto puede medirlo entre sus participantes.

## 3. Qué indicador ataca cada función

- **No pide computadora.** El registro entra por WhatsApp. Eso responde al 8,2 % de hogares rurales con computadora, no al 95,4 % que ya tiene smartphone. [7, 8] El dueño no instala un sistema: escribe, dicta o fotografía, y pide su panel con el mensaje `panel`. Si el hogar no tiene smartphone, como ocurre en el 25,7 % del nivel DE, el producto no tiene puerta de entrada. [7]
- **Usa el hábito que ya mide OSIPTEL.** Entre los internautas de la ERESTEL 2025, el 96 % usa internet para redes y mensajería, y el 82,5 % para llamadas por aplicaciones. [10] GemMype convierte ese mensaje en una operación. No exige crear una página web, presente solo en el 31,5 % de las pequeñas empresas que superan 150 UIT. [9]
- **Cubre inventario, no solo el comprobante.** En la encuesta empresarial, el módulo de compras e inventarios existía en el 31,9 % de las firmas que ya tenían un sistema de gestión, frente al 77,7 % con módulo contable-tributario. [9] GemMype registra la venta, la compra, el conteo, el gasto, el fiado y el abono, y actualiza el stock del catálogo. No emite comprobantes electrónicos ni calcula impuestos.
- **Reduce la capacitación inicial, sin afirmar que ya lo logró.** El 78,3 % de las empresas encuestadas en 2022 no capacitó a su personal en TIC. [9] La interfaz de GemMype es una frase o un audio, y el backend pregunta cuando una boleta puede ser compra, gasto o venta. Esa es una respuesta de diseño a esa fricción. Hace falta el piloto para saber cuántas correcciones exige cada tienda.
- **No resuelve la conexión.** La tienda necesita conectividad para que su mensaje llegue al sistema y se registre. El 20,5 % de hogares rurales con internet en casa da contexto, pero no mide acceso móvil ni uso de GemMype. [8] Tampoco crea crédito: el fiado es una cuenta por cliente, no una evaluación financiera.

El panel React y el acceso MCP usan el mismo registro por tienda. WhatsApp sigue siendo la entrada principal: no hace falta usar un cliente MCP para registrar por chat. [11, 12]

## 4. Cómo ayuda Gemini y cómo se conecta

**Flujo:** WhatsApp → webhook firmado de FastAPI → cola → agentes ADK con Gemini → validación de GemMype → almacenamiento → respuesta por WhatsApp y consulta en el panel. [6, 11]

1. **Entrada multimodal.** El backend verifica la firma de Meta y acepta el mensaje en la cola antes de procesarlo. ADK usa una etapa de percepción para los adjuntos y pasa el texto interpretado y el contexto pertinente al flujo de decisión. Ese contexto incluye el catálogo y los fiados pendientes. [4, 5, 11]
2. **Llamadas estructuradas.** Con *Function Calling*, el backend declara funciones como `registrar_venta` o `registrar_fiado`. Gemini propone nombres de funciones y argumentos; un solo mensaje puede generar más de una propuesta. Por ejemplo, «vendí dos leches y le fié un arroz a Rosa» puede generar una venta y un fiado, siempre que los productos estén identificados. El ejemplo de la presentación es simulado. [4, 6]
3. **Reglas fuera del modelo.** El backend filtra herramientas desconocidas y comprueba, según la operación, productos, cantidades y montos antes de aplicar cambios. Cuando la clasificación de una boleta requiere aclaración, puede preguntar si fue compra, gasto o venta. Las reglas reducen errores, pero un dato equivocado que parezca válido todavía puede necesitar corrección. [6]
4. **Configuración para el equipo.** En local, el backend puede usar `GEMINI_API_KEY` y `GOOGLE_GENAI_USE_VERTEXAI=FALSE`. La arquitectura de Cloud Run prevé Vertex AI con proyecto, región y credenciales de la cuenta de servicio, sin exportar claves. Los modelos de percepción y orquestación se ajustan por separado. La tienda no necesita una cuenta ni una clave de Gemini; el deck sigue siendo una simulación estática. [11]

El aporte de Gemini es interpretar mensajes y adjuntos variables y convertirlos en propuestas estructuradas. El aporte propio de GemMype es el catálogo y las reglas por tienda, el proceso de aclaración y el historial consultable. No se ofrece registro sin internet, facturación electrónica, cumplimiento automático ante SUNAT ni precisión garantizada. En un piloto conviene minimizar los datos de clientes y boletas que se envían al proveedor, informar qué se procesa y con qué finalidad, y acordar reglas de acceso y retención.

## 5. Estado de la implementación

- **Panel web:** React reúne el inventario, los fiados y los movimientos. El dueño pide `panel` por WhatsApp y recibe un enlace firmado para su tienda. Firebase Hosting sirve la interfaz y reenvía `/api/*` a Cloud Run; el panel actual refresca los datos consultando la API. [11]
- **Recuperación de WhatsApp:** la configuración de nube usa Cloud Tasks y Firestore; en local se usa una cola no durable y un almacén JSON. El trabajador admite reintentos de mensajes interrumpidos y conserva una ventana de deduplicación. Los movimientos y la marca de mensaje completado se guardan en la misma transacción; la respuesta de WhatsApp se envía después y puede fallar de forma independiente. [11]
- **MCP opcional:** clientes compatibles pueden consultar la tienda autorizada y ejecutar escrituras fijas validadas e idempotentes. Las funciones a medida son de solo lectura y solo se activan con aprobación del dueño. La prueba aislada por Cloudflare Tunnel documenta el flujo con Gemini, MCP Inspector y Claude Code; no comprobó Firestore ni la entrega real de Meta. [12]

## 6. Aporte esperado y cómo comprobarlo

Para el dueño, el valor potencial es dedicar menos pasos a registrar y encontrar las cuentas con mayor facilidad. Para la tienda, tener un historial consistente puede ayudar a decidir qué reponer, qué fiado revisar y qué gasto se repite. A nivel del sector, la apuesta es ofrecer una primera herramienta de gestión sin exigir que el negocio adopte de entrada un sistema más complejo. Son hipótesis de impacto, no resultados medidos.

**Piloto propuesto:** observar una semana del método habitual y luego probar GemMype durante cuatro semanas en 8–12 tiendas voluntarias de dos zonas con distinta conectividad. El 80,3 % en Lima Metropolitana y el 20,5 % rural son referencias agregadas de hogares con internet, no estimaciones para los distritos ni para las tiendas del piloto. [8] Registrar al inicio si cada tienda ya tenía computadora, smartphone y datos móviles. Una muestra así sirve para aprender, no para extrapolar al país.

- **Dispositivo nuevo:** proporción de tiendas que registran usando solo el celular que ya tenían. La meta de diseño es cero equipos comprados para la prueba.
- **Conexión:** movimientos que no se completan por falta de datos, separados de los que fallan por una foto ilegible o un producto fuera del catálogo.
- **Tiempo por movimiento válido:** mediana desde el inicio del mensaje hasta la confirmación, con las aclaraciones incluidas, frente a la semana base.
- **Exactitud del inventario:** diferencia entre el stock registrado y el conteo físico de un conjunto fijo de productos. Separar texto, audio y foto.
- **Uso sostenido y costo:** tiendas que siguen registrando cada semana, motivo de abandono y costo de Gemini, mensajería, infraestructura y soporte por tienda activa.

## Fuentes

1. PRODUCE, [*Las Mipyme en Cifras 2024*](https://www.producempresarial.pe/las-mipyme-en-cifras-2024/) y [nota oficial de resultados, publicada el 28 de noviembre de 2025](https://www.gob.pe/institucion/produce/noticias/1299194). Las cifras empresariales corresponden a **2024**, no al año de publicación.
2. INEI, EPEN, [*Población ocupada aumentó 1,5 % en el año 2025 a nivel nacional*](https://www.gob.pe/institucion/inei/noticias/1353666), publicada el 15 de febrero de 2026. Para la comparación territorial se usa el dato anual de 2025, no el del cuarto trimestre.
3. PRODUCE, [*APEC: PRODUCE impulsa nuevas oportunidades para las MIPYME peruanas*](https://www.gob.pe/institucion/produce/noticias/1440709), publicada el 7 de setiembre de 2026.
4. Google AI, [*Function calling with the Gemini API*](https://ai.google.dev/gemini-api/docs/function-calling).
5. Google AI, documentación de [audio](https://ai.google.dev/gemini-api/docs/audio) y [análisis de imágenes](https://ai.google.dev/gemini-api/docs/image-understanding).
6. GemMype, [integración y validación de llamadas](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/backend/app/modules/agentes/application.py), [flujo de WhatsApp](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/backend/app/modules/whatsapp/application.py) y [reglas de negocio](https://github.com/leosal123/Hackaton-dev-fest/tree/b9e5353/backend/app/modules/negocio).
7. OSIPTEL, ERESTEL 2025, [tenencia de smartphone en los hogares al cierre de 2025](https://www.gob.pe/institucion/osiptel/noticias/1395584-erestel-2025-cada-vez-mas-hogares-peruanos-cuentan-con-un-smartphone-cuantos-tienen), nota publicada el 22 de mayo de 2026. Mide hogares, no empresas.
8. INEI, ENAHO, [TIC en los hogares en el primer trimestre de 2025](https://www.gob.pe/institucion/inei/noticias/1195629-inei-58-9-de-los-hogares-del-pais-tiene-acceso-a-internet-en-el-primer-trimestre-de-2025), nota publicada el 27 de junio de 2025. El internet del hogar y la computadora del hogar son indicadores distintos de la telefonía móvil.
9. INEI, [*Perú: Tecnologías de Información y Comunicación en las Empresas, 2022*](https://www.gob.pe/institucion/inei/informes-publicaciones/7457052-peru-tecnologias-de-informacion-y-comunicacion-en-las-empresas-2022), publicado en 2025 con la Encuesta Económica Anual 2023. El módulo cubre grandes, medianas y pequeñas empresas con ventas mayores a 150 UIT. No incluye microempresas.
10. OSIPTEL, ERESTEL 2025, [usos de internet entre los internautas](https://www.gob.pe/institucion/osiptel/noticias/1397308-erestel-2025-tres-de-cada-cuatro-peruanos-usan-internet-para-acceder-a-la-banca-electronica), nota publicada el 26 de mayo de 2026. El 96 % y el 82,5 % son usos declarados por personas que utilizan internet, no una tasa de adopción empresarial de WhatsApp.
11. GemMype, [arquitectura del backend](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/.docs/backend/arquitectura.md), [orquestación ADK](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/.docs/backend/agentes.md), [cola y deduplicación](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/.docs/backend/cola.md) y [publicación en Firebase Hosting](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/README.md#publicar-el-frontend-en-firebase-hosting).
12. GemMype, [servidor MCP](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/.docs/mcp/servidor.md) y [validación en un túnel de prueba](https://github.com/leosal123/Hackaton-dev-fest/blob/b9e5353/.docs/mcp/tunel-local.md).
