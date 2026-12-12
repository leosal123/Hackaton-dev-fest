import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { PANEL, TIENDAS } from '../../test/datos.js'
import { montar, respuestaJson } from '../../test/montar.jsx'

function simularAncho(ancha) {
  vi.stubGlobal(
    'matchMedia',
    vi.fn((consulta) => ({ matches: ancha, media: consulta, addEventListener: vi.fn(), removeEventListener: vi.fn() })),
  )
}

function conStock(stock) {
  return { ...PANEL, inventario: { ...PANEL.inventario, arroz: { ...PANEL.inventario.arroz, stock } } }
}

let panelRespuesta
let comandos
let resolverComando

beforeEach(() => {
  sessionStorage.clear()
  panelRespuesta = PANEL
  comandos = []
  resolverComando = null
  simularAncho(true)
  vi.stubGlobal('fetch', vi.fn((url, init) => {
    const ruta = String(url)
    if (ruta.includes('/api/panel/comandos')) {
      comandos.push({ ruta, cuerpo: JSON.parse(init.body) })
      return new Promise((resolve) => {
        resolverComando = resolve
      })
    }
    if (ruta.startsWith('/api/tiendas')) return respuestaJson(TIENDAS)
    if (ruta.startsWith('/api/panel')) return respuestaJson(panelRespuesta)
    if (ruta.startsWith('/api/salud')) return respuestaJson({ ok: true, gemini: true, modelo: 'gemini' })
    return respuestaJson({ detail: 'no' }, 404)
  }))
})
afterEach(() => vi.unstubAllGlobals())

async function abrirPanel() {
  const montado = montar('/entrar')
  await userEvent.type(await screen.findByLabelText('Código de acceso'), 'codigo-de-prueba')
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  await userEvent.click(await screen.findByRole('link', { name: 'Bodega Doña Rosa' }))
  await screen.findByRole('heading', { name: 'Bodega Doña Rosa', level: 1 })
  return montado
}

async function guardarStock(valor) {
  await userEvent.click(screen.getByRole('button', { name: 'Ajustar stock de Arroz' }))
  const campo = await screen.findByLabelText(/Unidades en stock/)
  await userEvent.clear(campo)
  await userEvent.type(campo, String(valor))
  await userEvent.click(screen.getByRole('button', { name: 'Guardar' }))
}

describe('comandos optimistas del panel', () => {
  it('ajusta el stock antes de la respuesta y no deja que un refetch lo pise', async () => {
    const { cliente } = await abrirPanel()
    await guardarStock(3)

    const fila = screen.getByRole('row', { name: /^Arroz/ })
    expect(within(fila).getByText('3')).toBeInTheDocument()
    expect(comandos).toHaveLength(1)
    expect(comandos[0].ruta).toBe('/api/panel/comandos?tienda=abc123abc123')
    expect(comandos[0].cuerpo).toMatchObject({ tipo: 'ajustar_stock', datos: { producto: 'arroz', stock: 3 } })
    expect(comandos[0].cuerpo.idempotency_key).toMatch(/^[A-Za-z0-9_-]{8,64}$/)

    panelRespuesta = conStock(99)
    await cliente.invalidateQueries({ queryKey: ['panel'] })
    expect(within(fila).getByText('3')).toBeInTheDocument()
    expect(within(fila).queryByText('99')).not.toBeInTheDocument()

    panelRespuesta = conStock(3)
    resolverComando(respuestaJson(panelRespuesta))
    expect(await within(fila).findByText('3')).toBeInTheDocument()
  })

  it('revierte el stock si el servidor rechaza el ajuste', async () => {
    await abrirPanel()
    await guardarStock(3)
    expect(within(screen.getByRole('row', { name: /^Arroz/ })).getByText('3')).toBeInTheDocument()

    resolverComando(respuestaJson({ detail: 'No se pudo ajustar el stock.' }, 422))
    const fila = screen.getByRole('row', { name: /^Arroz/ })
    expect(await within(fila).findByText('12')).toBeInTheDocument()
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo ajustar el stock.')
  })

  it('conserva el abono si la clave ya estaba aplicada y luego sincroniza', async () => {
    await abrirPanel()
    await userEvent.click(screen.getByRole('button', { name: 'Registrar abono de Rosa' }))
    await userEvent.type(await screen.findByLabelText(/Monto que pagó/), '5')
    await userEvent.click(screen.getByRole('button', { name: 'Registrar abono' }))

    const fila = screen.getByRole('row', { name: /^Rosa/ })
    expect(within(fila).getByText(/7[.,]00/)).toBeInTheDocument()

    panelRespuesta = { ...PANEL, fiados: { Rosa: 7 }, kpis: { ...PANEL.kpis, por_cobrar: 7 } }
    resolverComando(respuestaJson({ detail: 'Comando ya aplicado' }, 409))
    expect(await within(fila).findByText(/7[.,]00/)).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('reintenta una caída de red con la misma clave de idempotencia', async () => {
    let intentos = 0
    fetch.mockImplementation((url, init) => {
      const ruta = String(url)
      if (ruta.includes('/api/panel/comandos')) {
        intentos += 1
        comandos.push({ ruta, cuerpo: JSON.parse(init.body) })
        if (intentos < 3) return Promise.reject(new TypeError('falló la red'))
        return respuestaJson(conStock(4))
      }
      if (ruta.startsWith('/api/tiendas')) return respuestaJson(TIENDAS)
      if (ruta.startsWith('/api/panel')) return respuestaJson(intentos >= 3 ? conStock(4) : PANEL)
      if (ruta.startsWith('/api/salud')) return respuestaJson({ ok: true, gemini: true, modelo: 'gemini' })
      return respuestaJson({ detail: 'no' }, 404)
    })

    await abrirPanel()
    await guardarStock(4)
    await waitFor(() => expect(comandos).toHaveLength(3))
    expect(within(screen.getByRole('row', { name: /^Arroz/ })).getByText('4')).toBeInTheDocument()
    expect(comandos.map((c) => c.cuerpo.idempotency_key)).toEqual([comandos[0].cuerpo.idempotency_key, comandos[0].cuerpo.idempotency_key, comandos[0].cuerpo.idempotency_key])
  })
})
