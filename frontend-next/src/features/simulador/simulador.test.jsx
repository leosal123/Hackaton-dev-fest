import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { montar, respuestaJson } from '../../test/montar.jsx'
import { guardarCola } from './cola.js'

function llamadasMensaje() {
  return fetch.mock.calls.filter((llamada) => String(llamada[0]).includes('/api/mensaje'))
}

beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal(
    'matchMedia',
    vi.fn(() => ({ matches: true, media: '', addEventListener: vi.fn(), removeEventListener: vi.fn() })),
  )
  vi.stubGlobal('fetch', vi.fn((url) => {
    if (String(url).includes('/api/mensaje')) {
      return respuestaJson({ respuesta: 'Anotado.', intencion: 'venta', modelo: 'gemini', ms: 321, llamadas: [], descartadas: [] })
    }
    return respuestaJson({ ok: true, gemini: true, modelo: 'gemini' })
  }))
})

afterEach(() => {
  localStorage.clear()
  vi.unstubAllGlobals()
})

describe('simulador como cliente de /api/mensaje', () => {
  it('con la señal cortada encola el ejemplo y no llama a la API', async () => {
    montar('/simulador')
    await screen.findByRole('heading', { name: 'Simulador' })
    await userEvent.click(screen.getByRole('button', { name: 'Con señal' }))
    await userEvent.click(screen.getByRole('button', { name: 'Venta' }))

    expect(screen.getByText('Vendí 2 leches y 1 arroz')).toBeInTheDocument()
    expect(screen.getByText('en cola')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Sin señal · 1 en cola/ })).toBeInTheDocument()
    expect(llamadasMensaje()).toHaveLength(0)
    expect(localStorage.getItem('gemmype.simulador.cola')).toContain('Vendí 2 leches y 1 arroz')
  })

  it('al volver la señal reenvía la cola a /api/mensaje', async () => {
    montar('/simulador')
    await screen.findByRole('heading', { name: 'Simulador' })
    await userEvent.click(screen.getByRole('button', { name: 'Con señal' }))
    await userEvent.click(screen.getByRole('button', { name: 'Fiado' }))
    await userEvent.click(screen.getByRole('button', { name: /Sin señal/ }))

    expect(await screen.findByText('Anotado.')).toBeInTheDocument()
    expect(screen.getByText(/Conexión recuperada · enviando 1 mensaje/)).toBeInTheDocument()
    expect(llamadasMensaje()).toHaveLength(1)
    expect(llamadasMensaje()[0][1].method).toBe('POST')
    expect(localStorage.getItem('gemmype.simulador.cola')).toBe('[]')
  })

  it('al abrir reproduce la cola guardada', async () => {
    guardarCola([{ id: 'q1', texto: 'Vendí 1 arroz', origen: 'texto', vista: 'Vendí 1 arroz' }])
    montar('/simulador')

    expect(await screen.findByText('Anotado.')).toBeInTheDocument()
    expect(screen.getByText('Vendí 1 arroz')).toBeInTheDocument()
    expect(llamadasMensaje()).toHaveLength(1)
  })
})
