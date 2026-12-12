import { afterEach, expect, it, vi } from 'vitest'
import { esperaDeReconexion, interpretarTrama } from './eventos.js'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.resetModules()
})

it('separa tramas SSE y deja el bloque incompleto', () => {
  const { eventos, resto } = interpretarTrama(': ping\n\nid: 4\nevent: ejecucion.paso\ndata: {"paso":1}\n\nid: 5\neve')
  expect(eventos).toEqual([{ id: '4', event: 'ejecucion.paso', data: '{"paso":1}' }])
  expect(resto).toBe('id: 5\neve')
})

it('espacia la reconexión hasta quince segundos', () => {
  expect(esperaDeReconexion(0)).toBe(1_000)
  expect(esperaDeReconexion(1)).toBe(1_600)
  expect(esperaDeReconexion(20)).toBe(15_000)
})

it('envía la credencial, reanuda con Last-Event-ID y reconecta', async () => {
  const vistos = []
  const fetch = vi.fn(async (_url, init) => {
    vistos.push(init.headers)
    const cuerpo = vistos.length === 1 ? 'id: 7\nevent: ejecucion.paso\ndata: {"paso":1}\n\n' : ''
    return new Response(cuerpo, { status: 200, headers: { 'content-type': 'text/event-stream' } })
  })
  vi.stubGlobal('fetch', fetch)
  const { conectarEventos } = await import('./eventos.js')
  const recibidos = []
  let detener
  detener = conectarEventos({
    ruta: '/api/panel/eventos',
    cabeceras: { 'X-Panel-Token': 'tok' },
    alEvento: (evento) => recibidos.push(evento),
    pausa: async () => {
      if (vistos.length >= 2) detener()
    },
  })
  await vi.waitFor(() => expect(vistos.length).toBeGreaterThanOrEqual(2))
  expect(recibidos).toEqual([{ id: '7', event: 'ejecucion.paso', data: '{"paso":1}' }])
  expect(vistos[0]).toMatchObject({ Accept: 'text/event-stream', 'X-Panel-Token': 'tok' })
  expect(vistos[0]['Last-Event-ID']).toBeUndefined()
  expect(vistos[1]['Last-Event-ID']).toBe('7')
  expect(fetch.mock.calls[0][0]).toBe('/api/panel/eventos')
})

it('ante 401 cierra la sesión y no reintenta', async () => {
  const fetch = vi.fn(async () => new Response('{}', { status: 401, headers: { 'content-type': 'application/json' } }))
  vi.stubGlobal('fetch', fetch)
  const { alCredencialInvalida } = await import('./cliente.js')
  const { conectarEventos } = await import('./eventos.js')
  const invalida = vi.fn()
  alCredencialInvalida(invalida)
  const pausa = vi.fn()
  conectarEventos({ ruta: '/api/panel/eventos', alEvento: vi.fn(), pausa })
  await vi.waitFor(() => expect(invalida).toHaveBeenCalledWith(401))
  expect(pausa).not.toHaveBeenCalled()
  expect(fetch).toHaveBeenCalledTimes(1)
})

it('ante 429 avisa y vuelve a intentar', async () => {
  const fetch = vi.fn(async () => new Response('{}', { status: 429 }))
  vi.stubGlobal('fetch', fetch)
  const { leerAviso, olvidarAviso } = await import('./cliente.js')
  const { conectarEventos } = await import('./eventos.js')
  let detener
  detener = conectarEventos({
    ruta: '/api/panel/eventos',
    alEvento: vi.fn(),
    pausa: async (ms) => {
      expect(ms).toBe(1_000)
      detener()
    },
  })
  await vi.waitFor(() => expect(leerAviso()).toMatch(/Demasiadas solicitudes/))
  detener()
  olvidarAviso()
})
