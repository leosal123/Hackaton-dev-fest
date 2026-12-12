
export const ESCENARIOS = [
  {
    id: 'voz-venta',
    nombre: 'Nota de voz: venta',
    entrada: { tipo: 'voz', duracion: '0:06', resumen: 'una nota de voz de 6 segundos', tipoMensaje: 'audio' },
    percepcion: {
      estado: 'ok',
      que: 'Gemini multimodal escucha el audio y lo transcribe a texto.',
      etiqueta: 'Transcripción',
      resultado: ['Vendí tres gaseosas a diez cincuenta cada una.'],
      anuncio: 'Gemini transcribe la nota de voz.',
    },
    orquestador: {
      nota: 'Gemini, con Function Calling en modo ANY, responde con una llamada a una herramienta.',
      llamadas: [{ nombre: 'registrar_venta', args: 'producto: "Gaseosa", cantidad: 3, precio: 10.50' }],
    },
    validador: {
      revisiones: [
        {
          nombre: 'registrar_venta',
          veredicto: 'aceptada',
          motivo: 'Gaseosa existe, hay stock (18 disponibles, pide 3) y el monto es válido.',
        },
      ],
    },
    persistencia: {
      estado: 'ok',
      que: 'aplicar_ops() guarda en el documento de la tienda, dentro de una transacción.',
      escrituras: ['Venta: 3 × Gaseosa = S/ 31.50', 'Stock de Gaseosa: 18 → 15'],
      anuncio: 'Se guarda la venta y baja el stock.',
    },
    respuesta: {
      mensaje: '✅ Listo, ya lo anoté: *Venta 3 × Gaseosa = S/ 31.50*',
      botones: [],
      panel: 'La venta aparece en el historial y el stock de Gaseosa baja a 15.',
    },
  },
  {
    id: 'foto-compra',
    nombre: 'Foto de boleta: compra',
    entrada: {
      tipo: 'foto',
      descripcion: 'Foto de una boleta del proveedor',
      resumen: 'una foto de una boleta del proveedor',
      tipoMensaje: 'image',
    },
    percepcion: {
      estado: 'ok',
      que: 'Gemini multimodal lee la foto y devuelve las líneas de la boleta.',
      etiqueta: 'Lo que lee en la foto',
      resultado: [
        'Arroz saco 5 kg × 4 a S/ 18.50',
        'Aceite vegetal botella 1 L × 6 a S/ 8.00',
        'Una tercera línea que no se alcanza a leer',
      ],
      anuncio: 'Gemini lee la boleta de la foto.',
    },
    orquestador: {
      nota: 'Gemini propone una compra por cada línea de la boleta.',
      llamadas: [
        { nombre: 'registrar_compra', args: 'producto: "Arroz", cantidad: 4, costo_unitario: 18.50' },
        { nombre: 'registrar_compra', args: 'producto: "Aceite vegetal", cantidad: 6, costo_unitario: 8.00' },
        { nombre: 'registrar_compra', args: 'producto: "(ilegible)", cantidad: 2, costo_unitario: 0' },
      ],
    },
    validador: {
      revisiones: [
        { nombre: 'registrar_compra · Arroz', veredicto: 'aceptada', motivo: 'El producto existe y el monto es válido.' },
        {
          nombre: 'registrar_compra · Aceite vegetal',
          veredicto: 'aceptada',
          motivo: 'El producto existe y el monto es válido.',
        },
        {
          nombre: 'registrar_compra · (ilegible)',
          veredicto: 'descartada',
          motivo: 'Monto no válido: el costo unitario es 0 y no hay un producto claro.',
        },
      ],
    },
    persistencia: {
      estado: 'ok',
      que: 'aplicar_ops() guarda solo lo aceptado, dentro de una transacción.',
      escrituras: ['Compra: 4 × Arroz = S/ 74.00 (stock 12 → 16)', 'Compra: 6 × Aceite vegetal = S/ 48.00 (stock 10 → 16)'],
      anuncio: 'Se guardan las dos compras aceptadas.',
    },
    respuesta: {
      mensaje:
        '✅ Listo, ya lo anoté:\n*Compra 4 × Arroz = S/ 74.00*\n*Compra 6 × Aceite vegetal = S/ 48.00*\nUna línea de la boleta no se pudo leer, así que no la anoté.',
      botones: [],
      panel: 'El stock de Arroz y de Aceite vegetal sube y las compras aparecen en el historial.',
    },
  },
  {
    id: 'ambiguo',
    nombre: 'Mensaje ambiguo: pide confirmación',
    entrada: { tipo: 'texto', texto: 'Vendí 3 de esos', resumen: 'el texto «Vendí 3 de esos»', tipoMensaje: 'text' },
    percepcion: {
      estado: 'omitido',
      que: 'Ya es texto: no hay audio ni foto que interpretar.',
      etiqueta: 'Texto recibido',
      resultado: ['Vendí 3 de esos'],
      anuncio: 'El mensaje ya es texto y pasa tal cual.',
    },
    orquestador: {
      nota: 'Gemini propone la venta, pero «esos» no nombra ningún producto.',
      llamadas: [{ nombre: 'registrar_venta', args: 'producto: (no indicado), cantidad: 3' }],
    },
    validador: {
      revisiones: [
        {
          nombre: 'registrar_venta',
          veredicto: 'propuesta',
          motivo: 'No se sabe qué producto es. En vez de inventarlo, pide confirmación con botones.',
        },
      ],
    },
    persistencia: {
      estado: 'omitido',
      que: 'No hay ninguna operación aprobada: no cambia ni el stock ni las ventas. Solo queda la traza del procesamiento.',
      escrituras: [],
      anuncio: 'No se guarda ninguna operación; solo queda la traza.',
    },
    respuesta: {
      mensaje: '¿Cuál de estos productos vendiste? Elige uno y lo anoto bien.',
      botones: ['Gaseosa', 'Leche evaporada', 'Arroz'],
      panel: 'El panel no cambia: todavía no hay nada que registrar.',
    },
  },
  {
    id: 'fiado-abono',
    nombre: 'Fiado y abono',
    entrada: {
      tipo: 'texto',
      texto: 'Le fié 3 fideos a Don Pedro y Rosa me pagó 5 soles',
      resumen: 'un texto con un fiado y un abono',
      tipoMensaje: 'text',
    },
    percepcion: {
      estado: 'omitido',
      que: 'Ya es texto: no hay audio ni foto que interpretar.',
      etiqueta: 'Texto recibido',
      resultado: ['Le fié 3 fideos a Don Pedro y Rosa me pagó 5 soles'],
      anuncio: 'El mensaje ya es texto y pasa tal cual.',
    },
    orquestador: {
      nota: 'Gemini separa el mensaje en dos operaciones distintas.',
      llamadas: [
        { nombre: 'registrar_fiado', args: 'cliente: "Don Pedro", producto: "Fideos", cantidad: 3' },
        { nombre: 'registrar_abono', args: 'cliente: "Rosa", monto: 5.00' },
      ],
    },
    validador: {
      revisiones: [
        { nombre: 'registrar_fiado', veredicto: 'aceptada', motivo: 'Fideos existe y hay stock (30 disponibles, pide 3).' },
        {
          nombre: 'registrar_abono',
          veredicto: 'aceptada',
          motivo: 'Rosa tiene deuda (S/ 12.00) y el abono no la supera.',
        },
      ],
    },
    persistencia: {
      estado: 'ok',
      que: 'aplicar_ops() guarda las dos operaciones juntas, dentro de una transacción.',
      escrituras: [
        'Fiado: 3 × Fideos = S/ 9.60 a Don Pedro (debe S/ 34.60)',
        'Stock de Fideos: 30 → 27',
        'Abono: S/ 5.00 de Rosa (debe S/ 7.00)',
      ],
      anuncio: 'Se guardan el fiado y el abono.',
    },
    respuesta: {
      mensaje:
        '✅ Listo, ya lo anoté:\n*Fiado 3 × Fideos = S/ 9.60 (Don Pedro)*\n*Abono S/ 5.00 (Rosa)*\nRosa ahora debe S/ 7.00.',
      botones: [],
      panel: 'La sección de fiados muestra las dos deudas actualizadas.',
    },
  },
]
