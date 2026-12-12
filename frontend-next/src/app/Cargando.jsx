import { Marca } from '../shared/ui/Marca.jsx'
import estilos from './Cargando.module.css'

export function Cargando() {
  return (
    <div className={estilos.pantalla}>
      <span className={estilos.marca}>
        <Marca tamano={48} />
      </span>
      <output>Cargando…</output>
    </div>
  )
}
