export const CLAVE_TEMA = 'gemmype-tema'
export const EVENTO_TEMA = 'gemmype:tema'

const consultaOscuro = () => window.matchMedia('(prefers-color-scheme: dark)')

function obtenerMeta() {
  let meta = document.querySelector('meta[name="color-scheme"]')
  if (!meta) {
    meta = document.createElement('meta')
    meta.name = 'color-scheme'
    document.head.append(meta)
  }
  return meta
}

export function leerPreferencia() {
  try {
    const valor = localStorage.getItem(CLAVE_TEMA)
    return valor === 'light' || valor === 'dark' ? valor : null
  } catch {
    return null
  }
}

export function aplicarPreferencia(preferencia) {
  obtenerMeta().content = preferencia ?? 'light dark'
  window.dispatchEvent(new Event(EVENTO_TEMA))
}

export function guardarPreferencia(preferencia) {
  try {
    if (preferencia) localStorage.setItem(CLAVE_TEMA, preferencia)
    else localStorage.removeItem(CLAVE_TEMA)
  } catch {
    return
  }
}

export function esquemaActual() {
  const contenido = obtenerMeta().content
  if (contenido === 'light' || contenido === 'dark') return contenido
  return consultaOscuro().matches ? 'dark' : 'light'
}

export function alternarEsquema() {
  const objetivo = esquemaActual() === 'dark' ? 'light' : 'dark'
  const sistema = consultaOscuro().matches ? 'dark' : 'light'
  const preferencia = objetivo === sistema ? null : objetivo
  guardarPreferencia(preferencia)
  aplicarPreferencia(preferencia)
}

export function suscribirEsquema(avisar) {
  const consulta = consultaOscuro()
  const alCambiarAlmacen = (evento) => {
    if (evento.key !== CLAVE_TEMA && evento.key !== null) return
    aplicarPreferencia(leerPreferencia())
  }
  window.addEventListener(EVENTO_TEMA, avisar)
  window.addEventListener('storage', alCambiarAlmacen)
  consulta.addEventListener('change', avisar)
  return () => {
    window.removeEventListener(EVENTO_TEMA, avisar)
    window.removeEventListener('storage', alCambiarAlmacen)
    consulta.removeEventListener('change', avisar)
  }
}
