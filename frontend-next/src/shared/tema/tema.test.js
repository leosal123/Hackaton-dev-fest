import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { alternarEsquema, CLAVE_TEMA, esquemaActual } from './tema.js'

const simularSistema = (oscuro) => {
  window.matchMedia = vi.fn(() => ({ matches: oscuro, addEventListener: vi.fn(), removeEventListener: vi.fn() }))
}
const meta = () => document.querySelector('meta[name="color-scheme"]')

describe('esquema de color', () => {
  beforeEach(() => {
    localStorage.clear()
    document.head.innerHTML = '<meta name="color-scheme" content="light dark">'
  })

  afterEach(() => vi.restoreAllMocks())

  it('sigue al sistema mientras no haya preferencia guardada', () => {
    simularSistema(true)
    expect(esquemaActual()).toBe('dark')
    simularSistema(false)
    expect(esquemaActual()).toBe('light')
  })

  it('alternar guarda el esquema opuesto al del sistema y lo refleja en el meta', () => {
    simularSistema(false)
    alternarEsquema()
    expect(localStorage.getItem(CLAVE_TEMA)).toBe('dark')
    expect(meta().content).toBe('dark')
  })

  it('alternar de vuelta al esquema del sistema borra la preferencia', () => {
    simularSistema(false)
    alternarEsquema()
    alternarEsquema()
    expect(localStorage.getItem(CLAVE_TEMA)).toBeNull()
    expect(meta().content).toBe('light dark')
  })
})
