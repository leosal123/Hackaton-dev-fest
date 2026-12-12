import { avisarEstadoHttp, baseApi } from './cliente.js'

export function rutaEventos(tienda) {
  return tienda ? `/api/panel/eventos?tienda=${encodeURIComponent(tienda)}` : '/api/panel/eventos'
}

export function interpretarTrama(buffer) {
  const partes = buffer.split('\n\n')
  const resto = partes.pop() ?? ''
  const eventos = []
  for (const bloque of partes) {
    const evento = tramaDe(bloque)
    if (evento) eventos.push(evento)
  }
  return { eventos, resto }
}

function tramaDe(bloque) {
  let id
  let event
  const data = []
  for (const linea of bloque.split('\n')) {
    if (!linea || linea.startsWith(':')) continue
    const sep = linea.indexOf(':')
    const campo = sep === -1 ? linea : linea.slice(0, sep)
    const valor = sep === -1 ? '' : linea.slice(sep + 1).replace(/^ /, '')
    if (campo === 'id') id = valor
    else if (campo === 'event') event = valor
    else if (campo === 'data') data.push(valor)
  }
  if (id === undefined && event === undefined && data.length === 0) return null
  return { id, event: event ?? 'message', data: data.join('\n') }
}

export function esperaDeReconexion(intento) {
  return Math.min(15_000, Math.round(1_000 * 1.6 ** intento))
}

function esperar(ms, signal) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(resolve, ms)
    const cortar = () => {
      clearTimeout(timer)
      reject(new DOMException('aborted', 'AbortError'))
    }
    if (signal.aborted) cortar()
    else signal.addEventListener('abort', cortar, { once: true })
  })
}

export function conectarEventos({ ruta, cabeceras = {}, alEvento, alConexion = () => {}, pausa = esperar }) {
  const control = new AbortController()
  let detenido = false
  let ultimoId = ''
  let intento = 0

  const parar = () => {
    detenido = true
    alConexion(false)
    control.abort()
  }

  const ciclo = async () => {
    while (!detenido) {
      let reconectar = true
      try {
        const respuesta = await fetch(`${baseApi()}${ruta}`, {
          method: 'GET',
          cache: 'no-store',
          credentials: 'omit',
          signal: control.signal,
          headers: {
            Accept: 'text/event-stream',
            ...cabeceras,
            ...(ultimoId ? { 'Last-Event-ID': ultimoId } : {}),
          },
        })
        if (respuesta.status === 401 || respuesta.status === 404 || respuesta.status === 429) {
          await respuesta.body?.cancel()
          avisarEstadoHttp(respuesta.status, { ruta, metodo: 'GET' })
          alConexion(false)
          if (respuesta.status !== 429) return
          throw new Error('limite')
        }
        const tipo = respuesta.headers.get('content-type') ?? ''
        if (!respuesta.ok || !respuesta.body || !tipo.includes('text/event-stream')) {
          await respuesta.body?.cancel()
          throw new Error('sse')
        }
        intento = 0
        alConexion(true)
        await consumir(respuesta.body, (evento) => {
          if (evento.id) ultimoId = evento.id
          if (evento.event?.startsWith('ejecucion')) alEvento(evento)
        })
        alConexion(false)
      } catch (error) {
        alConexion(false)
        reconectar = !detenido && !control.signal.aborted && error?.name !== 'AbortError'
      }
      if (!reconectar || detenido) return
      const ms = esperaDeReconexion(intento)
      intento += 1
      try {
        await pausa(ms, control.signal)
      } catch {
        return
      }
    }
  }

  ciclo()
  return parar
}

async function consumir(body, alEvento) {
  const lector = body.getReader()
  const decodificar = new TextDecoder()
  let resto = ''
  while (true) {
    const { done, value } = await lector.read()
    resto += decodificar.decode(value || new Uint8Array(), { stream: !done })
    const corte = interpretarTrama(resto)
    resto = corte.resto
    for (const evento of corte.eventos) alEvento(evento)
    if (done) return
  }
}
