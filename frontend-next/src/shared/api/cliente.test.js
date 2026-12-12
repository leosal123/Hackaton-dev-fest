import { afterEach, expect, it, vi } from 'vitest'

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
  vi.resetModules()
})

it('envía las credenciales al origen configurado para la API', async () => {
  vi.stubEnv('VITE_API_BASE_URL', 'https://api.gemmype.example/')
  const fetch = vi.fn().mockResolvedValue(Response.json({ ok: true }))
  vi.stubGlobal('fetch', fetch)
  const { pedir } = await import('./cliente.js')

  await expect(pedir('/api/panel', { cabeceras: { 'X-Panel-Token': 'prueba' } })).resolves.toEqual({ ok: true })
  expect(fetch).toHaveBeenCalledWith('https://api.gemmype.example/api/panel', expect.objectContaining({
    credentials: 'omit',
    headers: { Accept: 'application/json', 'X-Panel-Token': 'prueba' },
  }))
})

it('detecta cuando el hosting devuelve la SPA en lugar de la API', async () => {
  vi.stubEnv('VITE_API_BASE_URL', '')
  const fetch = vi.fn().mockResolvedValue(new Response('<html></html>'))
  vi.stubGlobal('fetch', fetch)
  const { ErrorApi, pedir } = await import('./cliente.js')

  await expect(pedir('/api/salud')).rejects.toBeInstanceOf(ErrorApi)
  expect(fetch).toHaveBeenCalledWith('/api/salud', expect.any(Object))
})

it('ante 401 y 404 de lectura borra la credencial, y ante 429 avisa sin cerrar sesión', async () => {
  vi.stubEnv('VITE_API_BASE_URL', '')
  const fetch = vi.fn()
  vi.stubGlobal('fetch', fetch)
  const { ErrorApi, alCredencialInvalida, leerAviso, olvidarAviso, pedir } = await import('./cliente.js')
  const invalida = vi.fn()
  alCredencialInvalida(invalida)

  fetch.mockResolvedValueOnce(Response.json({ detail: 'no' }, { status: 401 }))
  await expect(pedir('/api/panel')).rejects.toMatchObject({ status: 401 })
  expect(invalida).toHaveBeenCalledWith(401)

  fetch.mockResolvedValueOnce(Response.json({ detail: 'no' }, { status: 404 }))
  await expect(pedir('/api/tiendas')).rejects.toBeInstanceOf(ErrorApi)
  expect(invalida).toHaveBeenCalledWith(404)

  fetch.mockResolvedValueOnce(Response.json({ detail: 'no' }, { status: 404 }))
  await expect(pedir('/api/panel/comandos', { metodo: 'POST', cuerpo: { tipo: 'ajustar_stock' } })).rejects.toMatchObject({ status: 404 })
  expect(invalida).toHaveBeenCalledTimes(2)

  fetch.mockResolvedValueOnce(Response.json({ detail: 'no' }, { status: 404 }))
  await expect(pedir('/api/mensaje', { metodo: 'POST', formulario: new FormData() })).rejects.toMatchObject({ status: 404 })
  expect(invalida).toHaveBeenCalledTimes(2)

  fetch.mockResolvedValueOnce(Response.json({ detail: 'calma' }, { status: 429 }))
  await expect(pedir('/api/panel')).rejects.toMatchObject({ status: 429 })
  expect(invalida).toHaveBeenCalledTimes(2)
  expect(leerAviso()).toBe('Demasiadas solicitudes. Espera un minuto.')
  olvidarAviso()
  expect(leerAviso()).toBe('')
})
