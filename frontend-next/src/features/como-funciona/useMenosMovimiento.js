import { useSyncExternalStore } from 'react'

const CONSULTA = '(prefers-reduced-motion: reduce)'
const hayMatchMedia = () => typeof window !== 'undefined' && typeof window.matchMedia === 'function'

function suscribir(aviso) {
  if (!hayMatchMedia()) return () => {}
  const lista = window.matchMedia(CONSULTA)
  lista.addEventListener('change', aviso)
  return () => lista.removeEventListener('change', aviso)
}

const leer = () => hayMatchMedia() && window.matchMedia(CONSULTA).matches

export function useMenosMovimiento() {
  return useSyncExternalStore(suscribir, leer, () => false)
}
