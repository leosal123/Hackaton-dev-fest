import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { alternarEsquema, CLAVE_TEMA, esquemaActual } from './tema.js'

const simularSistema = (oscuro) => {
  window.matchMedia = vi.fn(() => ({ matches: oscuro, addEventListener: vi.fn(), removeEventListener: vi.fn() }))
}
const meta = () => document.querySelector('meta[name="color-scheme"]')

describe('esquema de color', () => {
  beforeEach(() => {
    localStorage.clear()
    document.head.innerHTML = '<meta name="color-scheme" content="light">'
  })

  afterEach(() => vi.restoreAllMocks())

  it('usa el claro de la marca mientras no haya preferencia guardada, aunque el sistema sea oscuro', () => {
    simularSistema(true)
    expect(esquemaActual()).toBe('light')
  })

  it('alternar guarda el oscuro y lo refleja en el meta', () => {
    simularSistema(true)
    alternarEsquema()
    expect(localStorage.getItem(CLAVE_TEMA)).toBe('dark')
    expect(meta().content).toBe('dark')
  })

  it('volver al claro borra la preferencia', () => {
    simularSistema(false)
    alternarEsquema()
    alternarEsquema()
    expect(localStorage.getItem(CLAVE_TEMA)).toBeNull()
    expect(meta().content).toBe('light')
  })
})
