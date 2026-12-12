export const ETAPAS = [
  {
    id: 'whatsapp',
    nombre: 'WhatsApp',
    corto: 'El dueño escribe',
    icono: 'simulador',
    tono: 'ganancia',
  },
  {
    id: 'webhook',
    nombre: 'Webhook seguro',
    corto: 'Meta avisa al backend',
    icono: 'agentes',
    tono: 'neutro',
  },
  {
    id: 'percepcion',
    nombre: 'Percepción',
    corto: 'Entiende audio y fotos',
    icono: 'ojo',
    tono: 'percepcion',
  },
  {
    id: 'orquestador',
    nombre: 'Orquestador (Gemini)',
    corto: 'Propone herramientas',
    icono: 'chispa',
    tono: 'orquestador',
  },
  {
    id: 'validador',
    nombre: 'Validador',
    corto: 'Acepta o descarta',
    icono: 'escudo',
    tono: 'validador',
  },
  {
    id: 'persistencia',
    nombre: 'Persistencia (Firestore)',
    corto: 'Guarda en la tienda',
    icono: 'archivo',
    tono: 'persistencia',
  },
  {
    id: 'respuesta',
    nombre: 'Respuesta por WhatsApp + Panel en vivo',
    corto: 'Confirma y actualiza',
    icono: 'panel',
    tono: 'ganancia',
  },
]

export const ULTIMO_PASO = ETAPAS.length - 1

export const VERIFICACIONES_WEBHOOK = [
  'Firma HMAC X-Hub-Signature-256 comprobada con el secreto de la app de Meta.',
  'El id del mensaje no se había visto antes: los repetidos se descartan.',
  'El número del dueño está entre los permitidos: los demás se ignoran.',
]

const plural = (n, uno, varios) => (n === 1 ? `${n} ${uno}` : `${n} ${varios}`)

export function anunciar(escenario, indice) {
  const { id } = ETAPAS[indice]
  switch (id) {
    case 'whatsapp':
      return `El dueño envía ${escenario.entrada.resumen}.`
    case 'webhook':
      return 'Se comprueba la firma, se descartan los mensajes repetidos y se ignoran los números no permitidos.'
    case 'percepcion':
      return escenario.percepcion.anuncio
    case 'orquestador':
      return `Gemini propone ${plural(escenario.orquestador.llamadas.length, 'llamada', 'llamadas')} a herramientas.`
    case 'validador': {
      const { revisiones } = escenario.validador
      if (revisiones.some((r) => r.veredicto === 'propuesta')) {
        return 'El Validador no puede resolver el mensaje y pide confirmación en vez de inventar.'
      }
      const aceptadas = revisiones.filter((r) => r.veredicto === 'aceptada').length
      const descartadas = revisiones.length - aceptadas
      return `El Validador acepta ${plural(aceptadas, 'operación', 'operaciones')} y descarta ${descartadas}.`
    }
    case 'persistencia':
      return escenario.persistencia.anuncio
    default:
      return escenario.respuesta.botones.length > 0
        ? 'El dueño recibe una pregunta con botones; el panel no cambia.'
        : 'El dueño recibe la confirmación y el panel se actualiza.'
  }
}
