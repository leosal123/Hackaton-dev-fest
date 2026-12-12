import { Icono } from './Icono.jsx'
import { estados, roles } from './roles.js'
import estilos from './Badge.module.css'

export function Badge({ rol, estado, children }) {
  const definicion = roles[rol] ?? estados[estado]
  const tono = rol ?? definicion?.tono

  return (
    <span className={estilos.badge} data-tono={tono}>
      {definicion && <Icono nombre={definicion.icono} tamano={16} />}
      {children ?? definicion?.etiqueta}
    </span>
  )
}
