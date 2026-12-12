import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { montar, respuestaJson } from '../test/montar.jsx'
import { PANEL, TIENDAS } from '../test/datos.js'
import { Layout } from './Layout.jsx'

beforeEach(() => {
  sessionStorage.clear()
  vi.stubGlobal('fetch', vi.fn((url) => {
    if (String(url).startsWith('/api/tiendas')) return respuestaJson(TIENDAS)
    if (String(url).startsWith('/api/panel')) return respuestaJson(PANEL)
    if (String(url).startsWith('/api/salud')) return respuestaJson({ ok: true, gemini: true, modelo: 'gemini' })
    return respuestaJson({ detail: 'no' }, 404)
  }))
})
afterEach(() => vi.unstubAllGlobals())

describe('rutas públicas', () => {
  it('la portada invita a registrarse y a probar', async () => {
    montar('/')
    expect(await screen.findByRole('heading', { name: 'Tú atiendes. Yo anoto.' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Probar sin registrarme' })).toHaveAttribute('href', '/simulador')
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument()
  })

  it('las vistas privadas llevan a la entrada sin sesión', async () => {
    montar('/tiendas')
    expect(await screen.findByRole('heading', { name: 'Entrar a GemMype' })).toBeInTheDocument()
  })

  it('el simulador es público', async () => {
    montar('/simulador')
    expect(await screen.findByRole('heading', { name: 'Simulador' })).toBeInTheDocument()
    expect(screen.getByText('Simulación: no se guarda nada en ninguna tienda.')).toBeInTheDocument()
  })

  it('muestra página no encontrada para rutas desconocidas', async () => {
    montar('/no-existe')
    expect(await screen.findByRole('heading', { name: 'Página no encontrada' })).toBeInTheDocument()
  })
})

describe('equipo y jurado', () => {
  it('entra con el código, ve las tiendas y abre el panel de una', async () => {
    montar('/entrar')
    await userEvent.type(await screen.findByLabelText('Código de acceso'), 'codigo-de-prueba')
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('heading', { name: 'Tiendas', level: 1 })).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith('/api/tiendas', expect.objectContaining({ headers: expect.objectContaining({ 'X-Panel-Clave': 'codigo-de-prueba' }) }))
    expect(sessionStorage.getItem('gemmype:sesion')).toContain('codigo-de-prueba')
    expect(localStorage.length).toBe(0)

    await userEvent.click(screen.getByRole('link', { name: 'Bodega Doña Rosa' }))
    expect(await screen.findByRole('heading', { name: 'Bodega Doña Rosa', level: 1 })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Inventario' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Salir' }))
    expect(sessionStorage.getItem('gemmype:sesion')).toBeNull()
  })

  it('un código incorrecto no abre sesión', async () => {
    fetch.mockImplementation(() => respuestaJson({ detail: 'Clave inválida' }, 401))
    montar('/entrar')
    await userEvent.type(await screen.findByLabelText('Código de acceso'), 'malo')
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Código incorrecto.')
    expect(sessionStorage.getItem('gemmype:sesion')).toBeNull()
  })
})

describe('layout', () => {
  it('indica la navegación pendiente mientras carga una ruta lazy', async () => {
    let resolver
    const pendiente = new Promise((resolve) => {
      resolver = resolve
    })
    montar('/', [
      {
        path: '/',
        Component: Layout,
        children: [
          { index: true, Component: () => <h1>Inicio</h1> },
          { path: 'entrar', lazy: () => pendiente },
        ],
      },
    ])
    await screen.findByRole('heading', { name: 'Inicio' })
    const estado = screen.getAllByRole('status')[0]
    expect(estado).toBeEmptyDOMElement()

    await userEvent.click(screen.getByRole('link', { name: 'Entrar' }))
    expect(estado).toHaveTextContent('Cargando…')

    resolver({ Component: () => <h1>Entrar</h1> })
    expect(await screen.findByRole('heading', { name: 'Entrar' })).toBeInTheDocument()
  })
})
