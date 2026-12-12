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
