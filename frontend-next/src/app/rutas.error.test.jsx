import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { recargar } from './recargar.js'
import { rutas } from './rutas.jsx'

vi.mock('./recargar.js', () => ({ recargar: vi.fn() }))
vi.mock('../features/tiendas/TiendasPage.jsx', () => {
  throw new Error('Failed to fetch dynamically imported module')
})

describe('rutas con fallo de carga', () => {
  afterEach(() => vi.clearAllMocks())

  it('conserva el layout, muestra el mensaje sin stack y permite reintentar', async () => {
    const router = createMemoryRouter(rutas, { initialEntries: ['/'] })
    render(<RouterProvider router={router} />)
    await screen.findByRole('heading', { name: 'Panel' })

    await userEvent.click(screen.getByRole('link', { name: 'Tiendas' }))

    const alerta = await screen.findByRole('alert')
    expect(alerta).toHaveTextContent('No se pudo cargar esta sección')
    expect(alerta).not.toHaveTextContent(/Failed to fetch|at /)
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(recargar).toHaveBeenCalledOnce()
  })

  it('muestra el error en la carga inicial sin pantalla en blanco', async () => {
    const router = createMemoryRouter(rutas, { initialEntries: ['/tiendas'] })
    render(<RouterProvider router={router} />)

    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo cargar esta sección')
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument()
  })
})
