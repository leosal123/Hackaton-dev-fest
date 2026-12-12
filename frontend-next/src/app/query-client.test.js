import { expect, it } from 'vitest'
import { huella } from '../shared/sesion/almacen.js'
import { claveCache, crearPersister } from './query-client.js'

it('deriva la clave de la caché desde la credencial y la borra al salir', () => {
  const firma = huella('t' + 'secreto')
  const clave = claveCache(firma)
  expect(clave).toBe(`gemmype:cache:${firma}`)
  expect(clave).toMatch(/^gemmype:cache:[0-9a-f]{8}$/)
  sessionStorage.setItem(clave, '{"buster":"secreto"}')
  crearPersister(firma).removeClient()
  expect(sessionStorage.getItem(clave)).toBeNull()
})
