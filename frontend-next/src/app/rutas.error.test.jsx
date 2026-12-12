import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { montar } from '../test/montar.jsx'
import { recargar } from './recargar.js'

vi.mock('./recargar.js', () => ({ recargar: vi.fn() }))
vi.mock('../features/simulador/SimuladorPage.jsx', () => {
  throw new Error('Failed to fetch dynamically imported module')
})

describe('rutas con fallo de carga', () => {
  afterEach(() => vi.clearAllMocks())

  it('conserva el layout, muestra el mensaje sin stack y permite reintentar', async () => {
    montar('/')
    await screen.findByRole('heading', { name: 'Tú atiendes. Yo anoto.' })

    await userEvent.click(screen.getByRole('link', { name: 'Probar' }))

    const alerta = await screen.findByRole('alert')
    expect(alerta).toHaveTextContent('No se pudo cargar esta sección')
    expect(alerta).not.toHaveTextContent(/Failed to fetch|at /)
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(recargar).toHaveBeenCalledOnce()
  })
})
