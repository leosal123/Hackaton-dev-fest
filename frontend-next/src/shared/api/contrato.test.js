import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { expect, it } from 'vitest'
import { CAMINOS } from './endpoints.js'
import { intervaloDeRespaldo } from './enVivo.js'

it('los caminos del cliente existen en OpenAPI', () => {
  const spec = JSON.parse(readFileSync(join(process.cwd(), '../backend/openapi.json'), 'utf8'))
  for (const camino of CAMINOS) expect(spec.paths).toHaveProperty(camino)
})

it('el polling solo corre cuando el SSE no está conectado', () => {
  expect(intervaloDeRespaldo(true, false, true)).toBe(false)
  expect(intervaloDeRespaldo(false, false, true)).toBe(2_500)
  expect(intervaloDeRespaldo(false, true, true)).toBe(15_000)
  expect(intervaloDeRespaldo(false, false, false)).toBe(false)
})
