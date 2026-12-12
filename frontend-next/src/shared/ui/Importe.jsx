import { partesImporte } from '../format/moneda.js'
import estilos from './Importe.module.css'

export function Importe({ valor }) {
  const partes = partesImporte(valor)
  if (!partes) return <span className={estilos.importe}>—</span>

  return (
    <span className={estilos.importe}>
      {partes.negativo && <span aria-hidden="true">−</span>}
      <span className={estilos.moneda}>S/</span>
      <span className={estilos.cifras}>{partes.cifras}</span>
      {partes.negativo && <span className="solo-lectores">negativo</span>}
    </span>
  )
}
