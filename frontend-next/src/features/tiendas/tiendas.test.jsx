import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { PANEL, TIENDAS } from '../../test/datos.js'
import { montar, respuestaJson } from '../../test/montar.jsx'

let tiendasRespuesta

beforeEach(() => {
  sessionStorage.clear()
  tiendasRespuesta = TIENDAS
  vi.stubGlobal('fetch', vi.fn((url) => {
    const ruta = String(url)
    if (ruta.startsWith('/api/tiendas')) return respuestaJson(tiendasRespuesta)
    if (ruta.startsWith('/api/panel')) return respuestaJson(PANEL)
    if (ruta.startsWith('/api/salud')) return respuestaJson({ ok: true, gemini: true, modelo: 'gemini' })
    return respuestaJson({ detail: 'no' }, 404)
  }))
})
afterEach(() => vi.unstubAllGlobals())

async function entrar() {
  montar('/entrar')
  await userEvent.type(await screen.findByLabelText('Código de acceso'), 'codigo-de-prueba')
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  await screen.findByRole('heading', { name: 'Tiendas', level: 1 })
}

describe('listado de tiendas', () => {
  it('resume ventas, movimientos y stock bajo', async () => {
    tiendasRespuesta = {
      ...TIENDAS,
      totales: { ...TIENDAS.totales, ventas_hoy_parciales: true },
      tiendas: [{ ...TIENDAS.tiendas[0], etapa: 'rubro', movimientos: 2, stock_bajo: 1 }],
    }
    await entrar()

    expect(screen.getByText('Registro abierto · hasta 50 tiendas · 150 mensajes al día por tienda')).toBeInTheDocument()
    expect(screen.getByText('Total parcial')).toBeInTheDocument()
    expect(screen.getByText(/2 movimientos/)).toBeInTheDocument()
    expect(screen.getByText(/registrándose/)).toBeInTheDocument()
    expect(screen.getByText('1 con stock bajo')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Bodega Doña Rosa' })).toHaveAttribute('href', '/panel?tienda=abc123abc123')
  })

  it('explica el vacío cuando nadie se ha registrado', async () => {
    tiendasRespuesta = { ...TIENDAS, tiendas: [], totales: { ...TIENDAS.totales, tiendas: 0, simuladas: 0, ventas_hoy: 0, movimientos: 0 } }
    await entrar()
    expect(screen.getByRole('heading', { name: 'Todavía no hay tiendas' })).toBeInTheDocument()
  })

  it('el dueño entra directo a su panel', async () => {
    sessionStorage.setItem('gemmype:sesion', JSON.stringify({ tipo: 't', valor: 'token-de-prueba' }))
    montar('/tiendas')
    expect(await screen.findByRole('heading', { name: 'Bodega Doña Rosa', level: 1 })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Tiendas', level: 1 })).not.toBeInTheDocument()
  })
})
