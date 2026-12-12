import { describe, expect, it } from 'vitest'
import { formatearImporte } from './moneda.js'

describe('formatearImporte', () => {
  it.each([
    [1284.5, 'S/ 1,284.50'],
    [0, 'S/ 0.00'],
    [-12, '−S/ 12.00'],
    [Number.NaN, '—'],
    [null, '—'],
  ])('formatea %s como %s', (valor, esperado) => {
    expect(formatearImporte(valor)).toBe(esperado)
  })
})
