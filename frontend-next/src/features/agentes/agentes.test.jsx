import { render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { PANEL } from '../../test/datos.js'
import { montar, respuestaJson } from '../../test/montar.jsx'
import { reiniciarEjecuciones } from '../../shared/api/ejecuciones.js'
import { FlujoEjecucion } from './FlujoEjecucion.jsx'

const TIENDA = 'abc123abc123'

function trama(id, event, data) {
  return `id: ${id}\nevent: ${event}\ndata: ${JSON.stringify(data)}\n\n`
}

function flujoAbierto(texto, signal) {
  const bytes = new TextEncoder().encode(texto)
  let entregado = false
  return {
    ok: true,
    status: 200,
    headers: { get: (nombre) => (nombre.toLowerCase() === 'content-type' ? 'text/event-stream' : null) },
    body: {
      cancel() {},
      getReader() {
        return {
          read() {
            if (!entregado) {
              entregado = true
              return Promise.resolve({ done: false, value: bytes })
            }
            return new Promise((resolve) => {
              const fin = () => resolve({ done: true, value: undefined })
              if (signal?.aborted) fin()
              else signal?.addEventListener('abort', fin, { once: true })
            })
          },
        }
      },
    },
  }
}

const audio = [
  trama(1, 'ejecucion.inicio', {
    id: 'ej-audio', tienda: TIENDA, resumen: 'Audio recibido', ts: Date.now(), agente: null, modelo: null, ms: 0, tokens: null, estado: 'en_curso', paso: 0, herramientas: null,
  }),
  trama(2, 'ejecucion.paso', {
    id: 'ej-audio', tienda: TIENDA, resumen: 'Transcribiendo', ts: Date.now(), agente: 'percepcion', modelo: 'gemini-flash-lite', ms: 0, tokens: null, estado: 'en_curso', paso: 1, herramientas: null,
  }),
  trama(3, 'ejecucion.paso', {
    id: 'ej-audio', tienda: TIENDA, resumen: 'Audio transcrito', ts: Date.now(), agente: 'percepcion', modelo: 'gemini-flash-lite', ms: 1840, tokens: { entrada: 950, salida: 60 }, estado: 'ok', paso: 1, herramientas: null,
  }),
  trama(4, 'ejecucion.paso', {
    id: 'ej-audio', tienda: TIENDA, resumen: '2 propuestas', ts: Date.now(), agente: 'orquestador', modelo: 'gemini-flash-lite', ms: 640, tokens: { entrada: 812, salida: 96 }, estado: 'ok', paso: 2, herramientas: [
      { nombre: 'registrar_venta', estado: 'propuesta', motivo: null },
      { nombre: 'registrar_fiado', estado: 'propuesta', motivo: null },
    ],
  }),
  trama(5, 'ejecucion.paso', {
    id: 'ej-audio', tienda: TIENDA, resumen: 'Revisó 2 herramientas', ts: Date.now(), agente: 'validador', modelo: null, ms: 2, tokens: null, estado: 'ok', paso: 3, herramientas: [
      { nombre: 'registrar_venta', estado: 'aceptada', motivo: null },
      { nombre: 'registrar_fiado', estado: 'descartada', motivo: 'fuera_de_catalogo' },
    ],
  }),
  trama(6, 'ejecucion.paso', {
    id: 'ej-audio', tienda: TIENDA, resumen: 'Guardó 1 operación', ts: Date.now(), agente: 'persistencia', modelo: null, ms: 90, tokens: null, estado: 'ok', paso: 4, herramientas: null,
  }),
  trama(7, 'ejecucion.fin', {
    id: 'ej-audio', tienda: TIENDA, resumen: 'Listo', ts: Date.now(), agente: null, modelo: null, ms: 3100, tokens: { entrada: 1762, salida: 156 }, estado: 'ok', paso: 0, herramientas: null,
  }),
].join('')

beforeEach(() => {
  sessionStorage.clear()
  reiniciarEjecuciones()
})

afterEach(() => {
  vi.unstubAllGlobals()
})

it('muestra el recorrido en vivo con modelo, ms y tokens a partir del SSE', async () => {
  sessionStorage.setItem('gemmype:sesion', JSON.stringify({ tipo: 't', valor: 'codigo-de-prueba' }))
  vi.stubGlobal('fetch', vi.fn((url, init) => {
    const ruta = String(url)
    if (ruta.includes('/api/panel/eventos')) return Promise.resolve(flujoAbierto(audio, init?.signal))
    if (ruta.startsWith('/api/panel')) return respuestaJson(PANEL)
    return respuestaJson({ detail: 'no' }, 404)
  }))

  montar('/agentes')

  const recorrido = await screen.findByRole('list', { name: 'Recorrido de la ejecución' })
  expect(screen.getByRole('heading', { name: 'Audio recibido' })).toBeInTheDocument()
  expect(screen.getByText('En vivo')).toBeInTheDocument()
  expect(within(recorrido).getByText('Entrada')).toBeInTheDocument()
  expect(within(recorrido).getByText('Percepción')).toBeInTheDocument()
  expect(within(recorrido).getByText('Orquestador')).toBeInTheDocument()
  expect(within(recorrido).getByText('Validador')).toBeInTheDocument()
  expect(within(recorrido).getByText('Persistencia')).toBeInTheDocument()
  expect(within(recorrido).getAllByText('gemini-flash-lite').length).toBeGreaterThan(0)
  expect(within(recorrido).getByText('1840 ms')).toBeInTheDocument()
  expect(within(recorrido).getByText('950/60 tokens')).toBeInTheDocument()
  expect(within(recorrido).getByText('640 ms')).toBeInTheDocument()
  expect(within(recorrido).getByText('812/96 tokens')).toBeInTheDocument()
  const propuestas = within(recorrido).getByRole('list', { name: 'Herramientas propuestas' })
  expect(within(propuestas).getAllByText('Propuesta')).toHaveLength(2)
  expect(within(propuestas).getByText('registrar_venta')).toBeInTheDocument()
  const revisadas = within(recorrido).getByRole('list', { name: 'Herramientas revisadas' })
  expect(within(revisadas).getByText('Aceptada')).toBeInTheDocument()
  expect(within(revisadas).getByText('Descartada')).toBeInTheDocument()
  expect(within(revisadas).getByText('fuera de catálogo')).toBeInTheDocument()
  expect(within(recorrido).getByText('90 ms')).toBeInTheDocument()
  expect(screen.getByText(/3100 ms/)).toBeInTheDocument()
  expect(screen.getByText(/1762\/156 tokens/)).toBeInTheDocument()
  expect(recorrido.querySelector('[data-paso="percepcion"]')).toHaveAttribute('data-estado', 'ok')
})

it('un mensaje de texto no inventa el paso de percepción', () => {
  render(
    <FlujoEjecucion
      enVivo
      ejecucion={{
        id: 'ej-texto',
        tienda: TIENDA,
        entrada: 'Texto recibido',
        ts: Date.now(),
        estado: 'ok',
        ms: 40,
        tokens: { entrada: 10, salida: 4 },
        cierre: 'Listo',
        pasos: [
          { paso: 1, agente: 'orquestador', modelo: 'gemini-flash-lite', ms: 30, tokens: { entrada: 10, salida: 4 }, estado: 'ok', resumen: 'Consulta', herramientas: [] },
          { paso: 2, agente: 'persistencia', modelo: null, ms: 0, tokens: null, estado: 'omitido', resumen: 'Sin operaciones', herramientas: [] },
        ],
      }}
    />,
  )
  expect(screen.getByText('Entrada')).toBeInTheDocument()
  expect(screen.queryByText('Percepción')).not.toBeInTheDocument()
  expect(screen.getAllByText(/Modelo/).length).toBeGreaterThan(0)
  expect(screen.getByText(/— tokens/)).toBeInTheDocument()
})

it('sin sesión lleva a la entrada', async () => {
  montar('/agentes')
  expect(await screen.findByRole('heading', { name: 'Entrar a GemMype' })).toBeInTheDocument()
})
