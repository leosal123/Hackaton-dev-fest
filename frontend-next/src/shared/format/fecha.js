export const ZONA = 'America/Lima'

const dia = new Intl.DateTimeFormat('en-CA', { timeZone: ZONA, year: 'numeric', month: '2-digit', day: '2-digit' })
const horaNumero = new Intl.DateTimeFormat('en-GB', { timeZone: ZONA, hour: '2-digit', hourCycle: 'h23' })
const horaMinuto = new Intl.DateTimeFormat('es-PE', { timeZone: ZONA, hour: '2-digit', minute: '2-digit' })
const fechaCorta = new Intl.DateTimeFormat('es-PE', { timeZone: ZONA, day: '2-digit', month: '2-digit', year: 'numeric' })

export const diaLima = (ts) => dia.format(new Date(ts))
export const esHoy = (ts, ahora = Date.now()) => diaLima(ts) === diaLima(ahora)
export const horaLima = (ts) => Number(horaNumero.format(new Date(ts))) % 24
export const hora = (ts) => horaMinuto.format(new Date(ts))
export const fecha = (ts) => fechaCorta.format(new Date(ts))

export function hace(ts, ahora = Date.now()) {
  if (!ts) return 'sin actividad'
  const s = Math.max(0, Math.round((ahora - ts) / 1000))
  if (s < 60) return 'ahora'
  if (s < 3600) return `hace ${Math.floor(s / 60)} min`
  if (s < 86400) return `hace ${Math.floor(s / 3600)} h`
  return `hace ${Math.floor(s / 86400)} d`
}
