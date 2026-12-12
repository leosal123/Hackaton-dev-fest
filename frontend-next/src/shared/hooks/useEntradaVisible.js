import { useEffect, useRef, useState } from 'react'

export function useEntradaVisible() {
  const ref = useRef(null)
  const [visible, marcarVisible] = useState(false)

  useEffect(() => {
    const elemento = ref.current
    if (!elemento || typeof IntersectionObserver === 'undefined') return

    const observador = new IntersectionObserver(([entrada]) => {
      if (!entrada?.isIntersecting) return
      marcarVisible(true)
      observador.disconnect()
    }, { threshold: 0.16 })

    observador.observe(elemento)
    return () => observador.disconnect()
  }, [])

  return { ref, 'data-movimiento-visible': visible ? '' : undefined }
}
