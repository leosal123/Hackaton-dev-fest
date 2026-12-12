const CLAVE = 'gemmype:sesion'

export function huella(valor) {
  let h = 0x811c9dc5
  for (const caracter of valor) {
    h ^= caracter.codePointAt(0)
    h = Math.imul(h, 0x01000193) >>> 0
  }
  return h.toString(16).padStart(8, '0')
}

const valida = (s) => s && (s.tipo === 't' || s.tipo === 'k') && typeof s.valor === 'string' && s.valor.length > 0 && s.valor.length <= 400

export function leerSesion() {
  try {
    const s = JSON.parse(sessionStorage.getItem(CLAVE) || 'null')
    return valida(s) ? s : null
  } catch {
    return null
  }
}

export function guardarSesion(s) {
  try {
    sessionStorage.setItem(CLAVE, JSON.stringify({ tipo: s.tipo, valor: s.valor }))
  } catch {
    return
  }
}

export function borrarSesion() {
  try {
    sessionStorage.removeItem(CLAVE)
    sessionStorage.removeItem('gemmype:tienda')
  } catch {
    return
  }
}

export function leerFragmento(hash = window.location.hash) {
  const m = /[#&](t|k)=([^&]+)/.exec(hash)
  if (!m) return null
  try {
    const s = { tipo: m[1], valor: decodeURIComponent(m[2]) }
    return valida(s) ? s : null
  } catch {
    return null
  }
}

export function limpiarFragmento() {
  window.history.replaceState(window.history.state, '', window.location.pathname + window.location.search)
}

export const cabecerasDe = (s) => (!s ? {} : s.tipo === 't' ? { 'X-Panel-Token': s.valor } : { 'X-Panel-Clave': s.valor })

const CLAVE_TIENDA = 'gemmype:tienda'
const ID_TIENDA = /^[A-Za-z0-9_-]{1,40}$/

export function tiendaElegida(desdeUrl) {
  try {
    if (desdeUrl && ID_TIENDA.test(desdeUrl)) {
      sessionStorage.setItem(CLAVE_TIENDA, desdeUrl)
      return desdeUrl
    }
    const guardada = sessionStorage.getItem(CLAVE_TIENDA)
    return guardada && ID_TIENDA.test(guardada) ? guardada : undefined
  } catch {
    return desdeUrl || undefined
  }
}
