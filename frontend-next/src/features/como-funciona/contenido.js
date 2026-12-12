export const MODULOS = ['whatsapp', 'agentes', 'negocio', 'panel', 'trazas', 'acceso']

export const REGISTRO = [
  { titulo: 'Escribes por primera vez', texto: 'El primer mensaje al número de GemMype crea tu tienda.' },
  { titulo: 'Eliges el rubro', texto: 'El bot te pregunta con botones: bodega, ferretería, botica, ropa…' },
  { titulo: 'Dices el nombre del negocio', texto: 'Lo escribes como un mensaje de texto.' },
  { titulo: 'Tu tienda queda lista', texto: 'Desde ahí puedes anotar ventas, fiados, abonos, gastos y compras.' },
]

export const COMANDOS = [
  { comando: 'hola', texto: 'Saluda al bot. Si es tu primer mensaje, empieza el registro.' },
  { comando: 'panel', texto: 'Te envía tu enlace personal al panel web. Vale 7 días.' },
  {
    comando: 'panel nuevo',
    texto: 'Crea un enlace nuevo e invalida los anteriores. Úsalo si lo perdiste o lo compartiste sin querer.',
  },
  { comando: 'ayuda', texto: 'Te recuerda qué puedes escribir y qué comandos existen.' },
]

export const VERIFICACION_WEBHOOK = [
  'Meta envía cada mensaje al backend con un POST a /webhook/whatsapp.',
  'El backend calcula el HMAC del cuerpo con el secreto de la app de Meta y lo compara con la cabecera X-Hub-Signature-256. Si la firma no coincide, el mensaje no se procesa.',
  'Cada mensaje trae un id. Si ya se procesó, se descarta: un reintento de Meta no duplica una venta.',
  'Solo se atienden los números permitidos. Los demás se ignoran.',
]

export const SEGURIDAD = [
  {
    titulo: 'Cada mensaje se firma',
    texto: 'El webhook solo se acepta si la firma HMAC X-Hub-Signature-256 coincide con el secreto de la app de Meta.',
  },
  {
    titulo: 'Secretos fuera del código',
    texto: 'Los secretos viven en Secret Manager de Google Cloud, no en el código ni en el navegador.',
  },
  {
    titulo: 'La IA propone, no ejecuta',
    texto:
      'Gemini solo sugiere llamadas a herramientas. Nada se guarda sin pasar por validar(), una función determinista que descarta lo que no cuadra.',
    rol: 'validador',
  },
  {
    titulo: 'Cada tienda, separada',
    texto: 'Los datos de cada tienda viven en su propio documento de Firestore y se escriben en una transacción.',
    rol: 'persistencia',
  },
  {
    titulo: 'Enlace del panel con token firmado',
    texto:
      'El token HMAC va en el fragmento #t= del enlace, que nunca viaja al servidor. Vale 7 días y «panel nuevo» invalida los anteriores.',
  },
  {
    titulo: 'Límites y reintentos seguros',
    texto:
      'Cada tienda tiene un límite de uso al día. Los ajustes de stock y los abonos del panel llevan clave de idempotencia: un reintento no se aplica dos veces.',
  },
]
