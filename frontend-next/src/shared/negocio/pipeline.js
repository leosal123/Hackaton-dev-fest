
const texto = (args) => {
  if (typeof args === 'string') return args
  try {
    return JSON.stringify(args)
  } catch {
    return ''
  }
}

const nombreBonito = (nombre) => nombre.replace(/^registrar_/, '').replaceAll('_', ' ')

export function pasosDe({ origen = 'texto', transcripcion = '', llamadas = [], descartadas = [], operaciones, modelo = '', ms = 0, persiste }) {
  const multimodal = origen === 'audio' || origen === 'voz' || origen === 'imagen' || origen === 'foto'
  const aceptadas = operaciones ? operaciones.length : Math.max(0, llamadas.length - descartadas.length)
  return [
    {
      rol: 'percepcion',
      estado: multimodal ? 'ok' : 'omitido',
      detalle: multimodal ? transcripcion || `Leyó el ${origen === 'audio' || origen === 'voz' ? 'audio' : 'archivo'}.` : 'Mensaje de texto: no necesita transcribir.',
    },
    {
      rol: 'orquestador',
      estado: llamadas.length ? 'ok' : 'omitido',
      detalle: llamadas.length ? `${modelo || 'Gemini'} propuso ${llamadas.length} ${llamadas.length === 1 ? 'acción' : 'acciones'}${ms ? ` en ${ms} ms` : ''}.` : 'No hubo acciones que registrar (consulta o conversación).',
      herramientas: llamadas.map((l) => ({ nombre: nombreBonito(l.nombre), args: texto(l.args), estado: 'propuesta' })),
    },
    {
      rol: 'validador',
      estado: llamadas.length ? (descartadas.length ? 'error' : 'ok') : 'omitido',
      detalle: descartadas.length ? `Descartó ${descartadas.length}: ${descartadas.join('; ')}` : llamadas.length ? 'Todo cuadra con el inventario y las reglas.' : 'Nada que validar.',
    },
    {
      rol: 'persistencia',
      estado: aceptadas ? (persiste ? 'ok' : 'omitido') : 'omitido',
      detalle: !aceptadas ? 'No se guardó nada.' : persiste ? `Guardó ${aceptadas} ${aceptadas === 1 ? 'operación' : 'operaciones'}.` : `Simulación: ${aceptadas} ${aceptadas === 1 ? 'operación lista' : 'operaciones listas'}, no se guarda nada.`,
    },
  ]
}

export const pasosDeTraza = (t) => pasosDe({ ...t, persiste: true })
export const pasosDeMensaje = (r, origen) => pasosDe({ ...r, origen, persiste: false })
