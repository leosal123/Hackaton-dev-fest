export function baseApi() {
  return (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '')
}

export class ErrorApi extends Error {
  constructor(status, mensaje) {
    super(mensaje)
    this.name = 'ErrorApi'
    this.status = status
  }
}

const MENSAJES = {
  401: 'El enlace o el código ya no es válido.',
  404: 'No encontramos esa tienda.',
  409: 'Esta operación ya se había registrado.',
  422: 'Los datos no son válidos.',
  429: 'Demasiadas solicitudes. Espera un minuto.',
}

const LECTURAS_DE_SESION = new Set(['/api/panel', '/api/tiendas', '/api/panel/eventos'])

let alInvalida = () => {}
let aviso = ''
let avisoTimer = 0
const oyentesAviso = new Set()

export function alCredencialInvalida(fn) {
  const anterior = alInvalida
  alInvalida = fn
  return () => {
    if (alInvalida === fn) alInvalida = anterior
  }
}

export function leerAviso() {
  return aviso
}

export function suscribirAviso(fn) {
  oyentesAviso.add(fn)
  return () => oyentesAviso.delete(fn)
}

export function olvidarAviso() {
  window.clearTimeout(avisoTimer)
  if (!aviso) return
  aviso = ''
  oyentesAviso.forEach((fn) => fn())
}

function publicarAviso(mensaje) {
  aviso = mensaje
  oyentesAviso.forEach((fn) => fn())
  window.clearTimeout(avisoTimer)
  avisoTimer = window.setTimeout(olvidarAviso, 60_000)
}

export function caminoDe(ruta) {
  return ruta.split('?')[0]
}

export function sesionInsostenible(status, metodo, ruta) {
  if (status === 401) return true
  return status === 404 && metodo === 'GET' && LECTURAS_DE_SESION.has(caminoDe(ruta))
}

export function avisarEstadoHttp(status, { ruta, metodo = 'GET' } = {}) {
  if (status === 429) {
    publicarAviso(MENSAJES[429])
    return
  }
  if (sesionInsostenible(status, metodo, ruta)) alInvalida(status)
}

export async function pedir(ruta, { cabeceras = {}, metodo = 'GET', cuerpo, formulario, senal } = {}) {
  let respuesta
  try {
    respuesta = await fetch(`${baseApi()}${ruta}`, {
      method: metodo,
      cache: 'no-store',
      credentials: 'omit',
      signal: senal ?? AbortSignal.timeout(45_000),
      headers: { Accept: 'application/json', ...(cuerpo ? { 'Content-Type': 'application/json' } : {}), ...cabeceras },
      body: cuerpo ? JSON.stringify(cuerpo) : formulario,
    })
  } catch {
    throw new ErrorApi(0, 'Sin conexión con el servidor.')
  }
  const datos = await respuesta.json().catch(() => null)
  if (!respuesta.ok) {
    avisarEstadoHttp(respuesta.status, { ruta, metodo })
    const detalle = typeof datos?.detail === 'string' ? datos.detail : null
    throw new ErrorApi(respuesta.status, detalle ?? MENSAJES[respuesta.status] ?? 'Algo salió mal en el servidor.')
  }
  if (datos === null) {
    throw new ErrorApi(respuesta.status, 'El servidor no devolvió una respuesta JSON válida.')
  }
  return datos
}
