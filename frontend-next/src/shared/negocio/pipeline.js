
const texto = (args) => {
  if (typeof args === 'string') return args
  try {
    return JSON.stringify(args)
  } catch {
    return ''
  }
}

const nombreBonito = (nombre) => nombre.replace(/^registrar_/, '').replaceAll('_', ' ')

export function pasosDe({ origen = 'texto', transcripcion = '', llamadas = [], descartadas = [], operaciones, modelo = '', ms = 0, guardadas }) {
  const multimodal = origen === 'audio' || origen === 'voz' || origen === 'imagen' || origen === 'foto'
  const aceptadas = operaciones ? operaciones.length : Math.max(0, llamadas.length - descartadas.length)
  const persistenciaReal = guardadas !== undefined
  const cantidad = persistenciaReal ? guardadas : aceptadas
  let detallePersistencia = 'No se guardó nada.'
  if (guardadas === null) detallePersistencia = 'No hay confirmación de persistencia.'
  else if (persistenciaReal && cantidad > 0) detallePersistencia = `Guardó ${cantidad} ${cantidad === 1 ? 'operación' : 'operaciones'}.`
  else if (!persistenciaReal && cantidad > 0) detallePersistencia = `Simulación: ${cantidad} ${cantidad === 1 ? 'operación lista' : 'operaciones listas'}, no se guarda nada.`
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
      estado: persistenciaReal && cantidad > 0 ? 'ok' : 'omitido',
      detalle: detallePersistencia,
    },
  ]
}

export const pasosDeTraza = (t) => pasosDe({ ...t, guardadas: t.operaciones_guardadas ?? null })
export const pasosDeMensaje = (r, origen) => pasosDe({ ...r, origen })
