import { render, screen } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { describe, expect, it } from 'vitest'
import { rutas } from './router.jsx'

describe('router', () => {
  it.each([
    ['/', 'Panel'],
    ['/tiendas', 'Tiendas'],
    ['/agentes', 'Agentes'],
    ['/simulador', 'Simulador'],
  ])('carga la ruta %s de forma diferida', async (ruta, titulo) => {
    const router = createMemoryRouter(rutas, { initialEntries: [ruta] })
    render(<RouterProvider router={router} />)
    expect(await screen.findByRole('heading', { name: titulo })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument()
  })
})
