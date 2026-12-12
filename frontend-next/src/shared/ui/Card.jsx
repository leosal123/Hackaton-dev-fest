import { Icono } from './Icono.jsx'
import { roles } from './roles.js'
import estilos from './Card.module.css'

export function Card({ as: Elemento = 'section', rol, children, ...resto }) {
  return (
    <Elemento className={estilos.card} data-tono={rol} {...resto}>
      {rol && (
        <span className={estilos.pestana}>
          <Icono nombre={roles[rol].icono} tamano={16} />
          {roles[rol].etiqueta}
        </span>
      )}
      {children}
    </Elemento>
  )
}
