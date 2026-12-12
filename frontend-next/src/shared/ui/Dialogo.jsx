import { useEffect, useRef } from 'react'
import estilos from './Dialogo.module.css'

export function Dialogo({ abierto, titulo, onCerrar, children }) {
  const ref = useRef(null)
  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (abierto && !d.open) {
      if (typeof d.showModal === 'function') d.showModal()
      else d.setAttribute('open', '')
    }
    if (!abierto && d.open) {
      if (typeof d.close === 'function') d.close()
      else d.removeAttribute('open')
    }
  }, [abierto])

  return (
    <dialog ref={ref} className={estilos.dialogo} aria-labelledby="titulo-dialogo" onClose={onCerrar}>
      <h2 id="titulo-dialogo">{titulo}</h2>
      {abierto && children}
    </dialog>
  )
}
