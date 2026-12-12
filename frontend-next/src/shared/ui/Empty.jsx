import { Icono } from './Icono.jsx'
import estilos from './Empty.module.css'

export function Empty({ icono = 'archivo', rol, titulo, nivel: Titulo = 'h2', children, ...resto }) {
  return (
    <div className={estilos.vacio} data-tono={rol} {...resto}>
      <span className={estilos.icono}>
        <Icono nombre={icono} tamano={28} />
      </span>
      <Titulo>{titulo}</Titulo>
      {children}
    </div>
  )
}
