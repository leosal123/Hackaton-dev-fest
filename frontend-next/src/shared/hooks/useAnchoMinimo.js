import { useSyncExternalStore } from 'react'

const hayMedios = () => typeof matchMedia === 'function'

export function useAnchoMinimo(rem) {
  const consulta = `(min-width: ${rem}rem)`
  return useSyncExternalStore(
    (avisar) => {
      if (!hayMedios()) return () => {}
      const medio = matchMedia(consulta)
      medio.addEventListener('change', avisar)
      return () => medio.removeEventListener('change', avisar)
    },
    () => hayMedios() && matchMedia(consulta).matches,
    () => false,
  )
}
