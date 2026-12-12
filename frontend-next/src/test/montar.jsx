import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { rutas } from '../app/rutas.jsx'
import { SesionProvider } from '../shared/sesion/SesionContext.jsx'

export function montar(ruta, definicion = rutas) {
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  const router = createMemoryRouter(definicion, { initialEntries: [ruta] })
  render(
    <QueryClientProvider client={cliente}>
      <SesionProvider alSalir={() => cliente.clear()}>
        <RouterProvider router={router} />
      </SesionProvider>
    </QueryClientProvider>,
  )
  return { router, cliente }
}

export function respuestaJson(datos, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(datos), { status, headers: { 'Content-Type': 'application/json' } }))
}
