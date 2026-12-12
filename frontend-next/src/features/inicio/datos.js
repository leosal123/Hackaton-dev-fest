
export const DESCRIPCION_TELEFONO =
  'Ejemplo de conversación: el dueño manda una nota de voz de 7 segundos y GemMype responde «Venta registrada: 2 gaseosas y 1 pan, al contado, S/ 9.00». Después pregunta si hay algo más que anotar.'

export const DESCRIPCION_PANEL =
  'Vista de ejemplo del panel privado de GemMype: ventas S/ 186.50, ganancia S/ 41.20, gastos S/ 85.00 y por cobrar S/ 58.00; un inventario donde dos productos tienen stock bajo; y una conversación de WhatsApp donde el dueño escribe «Fié S/ 12 a Rosa» y GemMype responde «Anotado. Rosa debe S/ 12».'

export const ONDA = [6, 12, 18, 10, 20, 14, 8, 16, 22, 12, 6, 14, 20, 10, 16, 22, 12, 8, 18, 14, 6, 10, 16, 8]

export const KPIS = [
  { clave: 'ventas', etiqueta: 'Ventas', valor: 'S/ 186.50' },
  { clave: 'ganancia', etiqueta: 'Ganancia', valor: 'S/ 41.20' },
  { clave: 'gastos', etiqueta: 'Gastos', valor: 'S/ 85.00' },
  { clave: 'cobrar', etiqueta: 'Por cobrar', valor: 'S/ 58.00' },
]

export const INVENTARIO = [
  { producto: 'Gaseosa 1.5 L', stock: 3, bajo: true },
  { producto: 'Azúcar 1 kg', stock: 2, bajo: true },
  { producto: 'Pan', stock: 40, bajo: false },
  { producto: 'Arroz 5 kg', stock: 18, bajo: false },
]

export const FUNCIONES = [
  {
    id: 'ventas',
    etiqueta: 'Ventas',
    titulo: 'Dices la venta y *queda anotada*',
    texto: 'Cuéntala como se la dirías a un ayudante de mostrador. Sin comandos y sin formularios.',
    items: [
      { icono: 'chispa', tono: 'orquestador', titulo: 'Habla como siempre', texto: 'Ventas, gastos y abonos en una sola frase.' },
      { icono: 'escudo', tono: 'validador', titulo: 'Valida antes de anotar', texto: 'Si algo no cuadra, te pregunta en vez de adivinar.' },
      { icono: 'stock', tono: 'stock', titulo: 'Baja el stock solo', texto: 'Cada venta descuenta lo que se llevó el cliente.' },
    ],
    chat: [
      { de: 'dueno', texto: 'Vendí 3 panes y 2 gaseosas, al contado' },
      { de: 'bot', titulo: '✓ Venta registrada', texto: '3 panes y 2 gaseosas', pie: ['Al contado', 'S/ 9.00'] },
      { de: 'dueno', texto: 'Gasté S/ 20 en harina' },
      { de: 'bot', texto: '✓ Gasto anotado: S/ 20.00' },
    ],
  },
  {
    id: 'fiados',
    etiqueta: 'Fiados',
    titulo: 'Fías sin miedo a *olvidarte*',
    texto: 'Cada fiado y cada abono quedan apuntados con nombre, monto y fecha.',
    items: [
      { icono: 'fiado', tono: 'fiado', titulo: 'Anota quién te debe', texto: 'Con el nombre, el monto y desde cuándo.' },
      { icono: 'ok', tono: 'ganancia', titulo: 'Registra los abonos', texto: 'Cuando alguien deja a cuenta, la deuda baja.' },
      { icono: 'aviso', tono: 'stock', titulo: 'Te dice cuánto te deben', texto: 'Pregunta «¿cuánto me deben?» y responde al toque.' },
    ],
    chat: [
      { de: 'dueno', texto: 'Fié S/ 12 a Rosa' },
      { de: 'bot', texto: 'Anotado. Rosa debe S/ 12' },
    ],
    lista: {
      titulo: 'Quién te debe',
      filas: [
        { nombre: 'Rosa', valor: 'S/ 12.00' },
        { nombre: 'Don Luis', valor: 'S/ 15.00' },
        { nombre: 'Maestro Juan', valor: 'S/ 31.00' },
      ],
      pie: ['Por cobrar', 'S/ 58.00'],
    },
  },
  {
    id: 'stock',
    etiqueta: 'Stock',
    titulo: 'Nunca te quedas *sin producto*',
    texto: 'GemMype lleva la cuenta de lo que tienes y te avisa antes de que se acabe.',
    items: [
      { icono: 'aviso', tono: 'stock', titulo: 'Avisa del stock bajo', texto: 'Te lo dice cuando algo está por acabarse.' },
      { icono: 'stock', tono: 'persistencia', titulo: 'Sabe cuánto queda', texto: 'Pregúntale por cualquier producto.' },
      { icono: 'ok', tono: 'ganancia', titulo: 'Repones a tiempo', texto: 'Sin clientes que se van con las manos vacías.' },
    ],
    chat: [
      { de: 'dueno', texto: '¿Cuántas gaseosas me quedan?' },
      { de: 'bot', texto: 'Te quedan 3 gaseosas. Stock bajo: conviene reponer.' },
    ],
    lista: {
      titulo: 'Inventario',
      filas: [
        { nombre: 'Gaseosa 1.5 L', valor: '3', alerta: true },
        { nombre: 'Azúcar 1 kg', valor: '2', alerta: true },
        { nombre: 'Pan', valor: '40' },
      ],
    },
  },
  {
    id: 'resumen',
    etiqueta: 'Resumen del día',
    titulo: 'Cierras la caja y *ya sabes cuánto ganaste*',
    texto: 'No solo cuánto vendiste: cuánto te quedó después de tus gastos.',
    items: [
      { icono: 'ganancia', tono: 'ganancia', titulo: 'Ganancia del día', texto: 'Ventas menos gastos, sin sacar cuentas.' },
      { icono: 'panel', tono: 'persistencia', titulo: 'Panel en vivo', texto: 'Míralo desde el celular o la computadora.' },
      { icono: 'fiado', tono: 'fiado', titulo: 'Lo que te deben', texto: 'Los fiados pendientes, a la vista.' },
    ],
    chat: [
      { de: 'dueno', texto: '¿Cómo me fue hoy?' },
      { de: 'bot', texto: 'Este es tu resumen de hoy:' },
    ],
    lista: {
      titulo: 'Resumen de hoy (montos de ejemplo)',
      filas: [
        { nombre: 'Ventas', valor: 'S/ 186.50' },
        { nombre: 'Ganancia', valor: 'S/ 41.20' },
        { nombre: 'Gastos', valor: 'S/ 85.00' },
        { nombre: 'Por cobrar', valor: 'S/ 58.00' },
      ],
    },
  },
  {
    id: 'fotos',
    etiqueta: 'Fotos y voz',
    titulo: 'Un audio o una foto, *y listo*',
    texto: 'Si no puedes escribir, mándalo como te sea más fácil. GemMype lo entiende.',
    items: [
      { icono: 'ojo', tono: 'percepcion', titulo: 'Escucha tus audios', texto: 'Una nota de voz de 7 segundos basta.' },
      { icono: 'archivo', tono: 'persistencia', titulo: 'Lee boletas y cuadernos', texto: 'Fotografía el papel y se pasa a registros.' },
      { icono: 'escudo', tono: 'validador', titulo: 'Te confirma antes de anotar', texto: 'Tú das el visto bueno si hay dudas.' },
    ],
    chat: [
      { de: 'dueno', voz: '0:07' },
      { de: 'bot', texto: 'Escuché: 2 gaseosas y 1 pan, S/ 9.00. ¿Lo anoto?' },
      { de: 'dueno', texto: 'Foto de la boleta del proveedor' },
      { de: 'bot', texto: 'Leí tu boleta: 12 productos, S/ 85.00. Gasto anotado.' },
    ],
  },
]

export const PROBLEMAS = [
  { icono: 'fiado', titulo: 'Cuadernos que se pierden', texto: 'Se mojan, se tachan o se quedan en casa.' },
  { icono: 'aviso', titulo: 'Fiados olvidados', texto: 'Nadie recuerda quién debe cuánto.' },
  { icono: 'stock', titulo: 'Stock que se acaba sin aviso', texto: 'Te enteras cuando el cliente ya preguntó.' },
  { icono: 'ganancia', titulo: 'No sabes cuánto ganaste', texto: 'Sabes lo que entró a la caja, no lo que te quedó.' },
]

export const SOLUCION = [
  { icono: 'ojo', titulo: 'Entiende voz y fotos', texto: 'Notas de voz, boletas y hojas del cuaderno pasan a texto.' },
  { icono: 'escudo', titulo: 'Valida antes de anotar', texto: 'Si algo no cuadra o es ambiguo, te pregunta en vez de inventar.' },
  { icono: 'panel', titulo: 'Panel en vivo', texto: 'Ventas, fiados e inventario al instante, desde el celular.' },
  { icono: 'aviso', titulo: 'Alertas de stock', texto: 'Te avisa antes de quedarte sin producto.' },
  { icono: 'ganancia', titulo: 'Resumen diario', texto: 'Cuánto vendiste y cuánto ganaste, al cerrar la caja.' },
  { icono: 'archivo', titulo: 'Datos privados con enlace personal', texto: 'Tu panel se abre con un enlace que vence. Con «panel nuevo» lo invalidas.' },
]

export const RUBROS = [
  {
    icono: 'tienda',
    nombre: 'Bodega',
    frase: '«¿Cuántas gaseosas me quedan?»',
    texto: 'Revisa tu stock y te avisa antes de que se acabe la mercadería.',
  },
  {
    icono: 'herramienta',
    nombre: 'Ferretería',
    frase: '«Fié 2 bolsas de cemento al maestro Juan»',
    texto: 'Apunta quién te debe, cuánto y desde cuándo. Nadie se olvida del fiado.',
  },
  {
    icono: 'cruz',
    nombre: 'Botica',
    frase: '«Vendí 3 pastillas para el dolor y 1 jarabe»',
    texto: 'Registra la venta y baja el stock sin que tengas que tocar un cuaderno.',
  },
  {
    icono: 'camisa',
    nombre: 'Tienda de ropa',
    frase: '«Doña Rosa se llevó 2 polos y dejó S/ 20 a cuenta»',
    texto: 'Anota la venta y el abono. Cuando vuelva, ya sabes cuánto falta.',
  },
  {
    icono: 'libro',
    nombre: 'Librería',
    frase: '«Gasté S/ 80 en cuadernos para reponer»',
    texto: 'Guarda el gasto y lo descuenta, para que veas lo que de verdad te queda.',
  },
  {
    icono: 'olla',
    nombre: 'Restaurante o menú',
    frase: '«Hoy salieron 25 menús y 10 gaseosas»',
    texto: 'Suma tus ventas del día y te dice cuánto vendiste al cerrar.',
  },
]

export const DIA = [
  {
    hora: '7:00 a. m.',
    icono: 'tienda',
    titulo: 'Abres la tienda',
    texto: 'Subes la cortina. Tu ayudante ya está en tu WhatsApp, listo para anotar.',
  },
  {
    hora: 'Mediodía',
    icono: 'microfono',
    titulo: 'Mandas un audio',
    texto: 'Entre cliente y cliente le dices «vendí 3 panes y 2 gaseosas». Sin escribir y sin soltar la caja.',
  },
  {
    hora: 'Tarde',
    icono: 'fiado',
    titulo: 'Fías a un vecino',
    texto: '«Fié S/ 15 a don Luis». Queda apuntado con nombre, monto y fecha.',
  },
  {
    hora: 'Noche',
    icono: 'luna',
    titulo: 'Recibes tu resumen',
    texto: 'Cierras la caja y le preguntas «¿cómo me fue hoy?». Te responde algo así:',
    resumen: true,
  },
]

export const INCLUYE_PILOTO = [
  'Asistente por WhatsApp: ventas, gastos, fiados, abonos y stock',
  'Panel privado en vivo, con tu enlace personal',
  'Alertas de stock bajo',
  'Resumen del día con tu ganancia',
]

export const AGENTES = [
  {
    icono: 'ojo',
    rol: 'percepcion',
    nombre: 'Percepción',
    texto: 'Entiende las notas de voz y las fotos de boletas o cuadernos, y las pasa a texto.',
  },
  {
    icono: 'chispa',
    rol: 'orquestador',
    nombre: 'Orquestador',
    texto: 'Gemini con llamadas a funciones: decide qué hay que anotar, sea una venta, un gasto, un fiado, un abono o stock.',
  },
  {
    icono: 'escudo',
    rol: 'validador',
    nombre: 'Validador',
    texto: 'Reglas de negocio que descartan lo que no cuadra. Si algo es ambiguo, pregunta en vez de inventar.',
  },
  {
    icono: 'archivo',
    rol: 'persistencia',
    nombre: 'Persistencia',
    texto: 'Guarda lo que pasó la validación, para el panel en vivo y para tus preguntas.',
  },
]
