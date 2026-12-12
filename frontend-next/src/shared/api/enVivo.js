import { useSyncExternalStore } from 'react'

let enVivo = false
const oyentes = new Set()

export function fijarEnVivo(valor) {
  if (enVivo === valor) return
  enVivo = valor
  oyentes.forEach((fn) => fn())
}

export function estaEnVivo() {
  return enVivo
}

export function useEnVivo() {
  return useSyncExternalStore(
    (fn) => {
      oyentes.add(fn)
      return () => oyentes.delete(fn)
    },
    () => enVivo,
    () => false,
  )
}

export function intervaloDeRespaldo(conectado, hayError, documentoVisible, normal = 2_500) {
  if (conectado) return false
  if (hayError) return 15_000
  return documentoVisible ? normal : false
}
