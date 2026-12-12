import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { describe, expect, it } from 'vitest'
import { Layout } from './Layout.jsx'
import { rutas } from './rutas.jsx'

const montar = (ruta, definicion = rutas) => {
  const router = createMemoryRouter(definicion, { initialEntries: [ruta] })
  render(<RouterProvider router={router} />)
  return router
}

describe('rutas', () => {
  it.each([
    ['/', 'Panel'],
    ['/tiendas', 'Tiendas'],
    ['/agentes', 'Agentes'],
    ['/simulador', 'Simulador'],
  ])('renderiza %s dentro del layout', async (ruta, titulo) => {
    montar(ruta)
    expect(await screen.findByRole('heading', { name: titulo })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument()
  })

  it('muestra el fallback mientras carga la ruta inicial', async () => {
    montar('/tiendas')
    expect(screen.getByRole('status')).toHaveTextContent('Cargando…')
    expect(await screen.findByRole('heading', { name: 'Tiendas' })).toBeInTheDocument()
  })

  it('cambia de página y de aria-current al hacer clic', async () => {
    montar('/')
    await screen.findByRole('heading', { name: 'Panel' })
    expect(screen.getByRole('link', { name: 'Panel' })).toHaveAttribute('aria-current', 'page')

    await userEvent.click(screen.getByRole('link', { name: 'Agentes' }))

    expect(await screen.findByRole('heading', { name: 'Agentes' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Agentes' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('link', { name: 'Panel' })).not.toHaveAttribute('aria-current')
  })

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
          { path: 'tiendas', lazy: () => pendiente },
        ],
      },
    ])
    await screen.findByRole('heading', { name: 'Inicio' })
    expect(screen.getByRole('status')).toBeEmptyDOMElement()

    await userEvent.click(screen.getByRole('link', { name: 'Tiendas' }))
    expect(screen.getByRole('status')).toHaveTextContent('Cargando…')

    resolver({ Component: () => <h1>Tiendas</h1> })
    expect(await screen.findByRole('heading', { name: 'Tiendas' })).toBeInTheDocument()
    expect(screen.getByRole('status')).toBeEmptyDOMElement()
  })

  it('muestra página no encontrada para rutas desconocidas', async () => {
    montar('/no-existe')
    expect(await screen.findByRole('heading', { name: 'Página no encontrada' })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument()
  })
})
