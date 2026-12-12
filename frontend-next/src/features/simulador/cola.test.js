import { describe, expect, it } from 'vitest'
import { archivoDeItem, guardarCola, haySenal, leerCola, prepararItem } from './cola.js'

describe('cola offline del simulador', () => {
  it('hay señal solo si el navegador está en línea y nadie cortó la demo', () => {
    expect(haySenal()).toBe(true)
    expect(haySenal({ sinSenal: true })).toBe(false)
    expect(haySenal({ navegadorEnLinea: false })).toBe(false)
  })

  it('persiste texto y descarta basura', () => {
    const memoria = new Map()
    const almacen = {
      getItem: (clave) => memoria.get(clave) ?? null,
      setItem: (clave, valor) => memoria.set(clave, valor),
    }
    guardarCola([{ id: 'a', texto: 'Vendí 1 arroz', origen: 'texto', vista: 'Vendí 1 arroz' }, { id: 1 }], almacen)
    expect(leerCola(almacen)).toEqual([{ id: 'a', texto: 'Vendí 1 arroz', origen: 'texto', vista: 'Vendí 1 arroz' }])
    almacen.getItem = () => '{'
    expect(leerCola(almacen)).toEqual([])
  })

  it('conserva el audio en la cola para reenviarlo tal cual', async () => {
    const archivo = new File(['opus'], 'nota.webm', { type: 'audio/webm' })
    const item = await prepararItem({ id: 'voz', texto: '', origen: 'audio', vista: 'Nota de voz', archivo })
    expect(item.archivo).toBeUndefined()
    expect(item.dataURL).toMatch(/^data:audio\/webm;base64,/)
    const recuperado = archivoDeItem(item)
    expect(recuperado.name).toBe('nota.webm')
    expect(recuperado.type).toBe('audio/webm')
    expect(await recuperado.text()).toBe('opus')
  })
})
