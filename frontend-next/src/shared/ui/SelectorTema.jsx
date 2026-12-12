import { useSyncExternalStore } from 'react'
import { alternarEsquema, esquemaActual, suscribirEsquema } from '../tema/tema.js'
import { Icono } from './Icono.jsx'
import estilos from './SelectorTema.module.css'

export function SelectorTema() {
  const esquema = useSyncExternalStore(suscribirEsquema, esquemaActual)
  const oscuro = esquema === 'dark'

  return (
    <button
      type="button"
      className={estilos.selector}
      onClick={alternarEsquema}
      aria-label={oscuro ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'}
    >
      <Icono nombre={oscuro ? 'sol' : 'luna'} tamano={22} />
    </button>
  )
}
