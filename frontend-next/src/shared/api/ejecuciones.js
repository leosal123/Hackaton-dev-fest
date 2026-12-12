import { useSyncExternalStore } from 'react'

const AGENTES = new Set(['percepcion', 'orquestador', 'validador', 'persistencia'])
const ESTADOS_PASO = new Set(['en_curso', 'ok', 'omitido', 'error'])
const VACIO = []
export const RETENCION_EJECUCIONES = 20

let ejecuciones = VACIO
const oyentes = new Set()

function emitir() {
  oyentes.forEach((fn) => fn())
}

function recortar(lista) {
  return lista.length > RETENCION_EJECUCIONES ? lista.slice(0, RETENCION_EJECUCIONES) : lista
}

function tokensDe(tokens) {
  if (!tokens || typeof tokens.entrada !== 'number' || typeof tokens.salida !== 'number') return null
  return { entrada: tokens.entrada, salida: tokens.salida }
}

function ejecucionNueva(data) {
  return {
    id: data.id,
    tienda: typeof data.tienda === 'string' ? data.tienda : '',
    entrada: typeof data.resumen === 'string' ? data.resumen : '',
    ts: typeof data.ts === 'number' ? data.ts : 0,
    estado: 'en_curso',
    ms: null,
    tokens: null,
    cierre: '',
    pasos: [],
  }
}

function idValido(data) {
  return Boolean(data) && typeof data.id === 'string' && data.id.length > 0 && data.id.length <= 64
}

function conInicio(lista, data) {
  const resto = lista
    .filter((ejecucion) => ejecucion.id !== data.id)
    .map((ejecucion) => (ejecucion.estado === 'en_curso' ? { ...ejecucion, estado: 'interrumpida' } : ejecucion))
  return recortar([ejecucionNueva(data), ...resto])
}

function pasoDe(data) {
  const herramientas = Array.isArray(data.herramientas)
    ? data.herramientas.filter((herramienta) => herramienta && typeof herramienta.nombre === 'string').map((herramienta) => ({
      nombre: herramienta.nombre,
      estado: herramienta.estado,
      motivo: herramienta.motivo ?? null,
    }))
    : []
  return {
    paso: data.paso,
    agente: data.agente,
    modelo: typeof data.modelo === 'string' ? data.modelo : null,
    ms: typeof data.ms === 'number' ? data.ms : 0,
    tokens: tokensDe(data.tokens),
    estado: data.estado,
    resumen: typeof data.resumen === 'string' ? data.resumen : '',
    herramientas,
  }
}

function conPaso(lista, data) {
  if (!AGENTES.has(data.agente) || !Number.isInteger(data.paso) || data.paso < 1 || !ESTADOS_PASO.has(data.estado)) return lista
  const paso = pasoDe(data)
  const indice = lista.findIndex((ejecucion) => ejecucion.id === data.id)
  if (indice === -1) return recortar([{ ...ejecucionNueva(data), entrada: '', pasos: [paso] }, ...lista])
  const actual = lista[indice]
  const pasos = actual.pasos.filter((previo) => previo.paso !== paso.paso)
  pasos.push(paso)
  pasos.sort((a, b) => a.paso - b.paso)
  const copia = lista.slice()
  copia[indice] = { ...actual, pasos }
  return copia
}

function conFin(lista, data) {
  if (data.estado !== 'ok' && data.estado !== 'error') return lista
  const cerrada = {
    ...(lista.find((ejecucion) => ejecucion.id === data.id) ?? { ...ejecucionNueva(data), entrada: '' }),
    estado: data.estado,
    ms: typeof data.ms === 'number' ? data.ms : 0,
    tokens: tokensDe(data.tokens),
    cierre: typeof data.resumen === 'string' ? data.resumen : '',
  }
  const indice = lista.findIndex((ejecucion) => ejecucion.id === data.id)
  if (indice === -1) return recortar([cerrada, ...lista])
  const copia = lista.slice()
  copia[indice] = cerrada
  return copia
}

export function aplicarEvento(lista, event, data) {
  if (!idValido(data)) return lista
  if (event === 'ejecucion.inicio') return conInicio(lista, data)
  if (event === 'ejecucion.paso') return conPaso(lista, data)
  if (event === 'ejecucion.fin') return conFin(lista, data)
  return lista
}

export function estadoDeEjecucion(ejecucion, enVivo) {
  if (ejecucion.estado === 'ok' || ejecucion.estado === 'error' || ejecucion.estado === 'interrumpida') return ejecucion.estado
  return enVivo ? 'en_curso' : 'interrumpida'
}

export function reiniciarEjecuciones() {
  if (ejecuciones.length === 0) return
  ejecuciones = VACIO
  emitir()
}

export function incorporarTrama(trama) {
  let data = trama?.data
  if (typeof data === 'string') {
    try {
      data = JSON.parse(data)
    } catch {
      return
    }
  }
  const siguiente = aplicarEvento(ejecuciones, trama?.event, data)
  if (siguiente === ejecuciones) return
  ejecuciones = siguiente
  emitir()
}

export function leerEjecuciones() {
  return ejecuciones
}

export function useEjecuciones() {
  return useSyncExternalStore(
    (fn) => {
      oyentes.add(fn)
      return () => oyentes.delete(fn)
    },
    () => ejecuciones,
    () => VACIO,
  )
}
