import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { claveCache } from '../../app/query-client.js'
import { SesionProvider, useSesion } from './SesionContext.jsx'
import { huella } from './almacen.js'

afterEach(() => {
  sessionStorage.clear()
  window.history.replaceState(null, '', '/')
})

function Probe() {
  const { tipo, salir } = useSesion()
  return (
    <button type="button" onClick={salir}>
      {tipo ?? 'nadie'}
    </button>
  )
}

it('guarda #k= en sessionStorage y lo quita de la URL', () => {
  window.history.replaceState(null, '', '/entrar#k=codigo-equipo')
  render(
    <SesionProvider>
      <Probe />
    </SesionProvider>,
  )
  expect(screen.getByRole('button')).toHaveTextContent('equipo')
  expect(sessionStorage.getItem('gemmype:sesion')).toContain('codigo-equipo')
  expect(window.location.hash).toBe('')
  expect(window.location.pathname).toBe('/entrar')
})

it('al salir borra la credencial y pide borrar la caché de esa huella', async () => {
  const alSalir = vi.fn()
  window.history.replaceState(null, '', '/panel#t=abc.def')
  render(
    <SesionProvider alSalir={alSalir}>
      <Probe />
    </SesionProvider>,
  )
  expect(screen.getByRole('button')).toHaveTextContent('dueno')
  await userEvent.click(screen.getByRole('button'))
  expect(sessionStorage.getItem('gemmype:sesion')).toBeNull()
  expect(alSalir).toHaveBeenCalledWith(claveCache(huella('tabc.def')))
  expect(screen.getByRole('button')).toHaveTextContent('nadie')
})
