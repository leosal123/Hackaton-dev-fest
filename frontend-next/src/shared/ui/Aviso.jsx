import { Icono } from './Icono.jsx'
import estilos from './Pagina.module.css'

export function Aviso({ tono, icono = 'aviso', children, ...resto }) {
  return (
    <div className={estilos.aviso} data-tono={tono} {...resto}>
      <Icono nombre={icono} tamano={20} />
      <span>{children}</span>
    </div>
  )
}
