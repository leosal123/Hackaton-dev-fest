import { Icono } from './Icono.jsx'
import { roles } from './roles.js'
import estilos from './Stat.module.css'

export function Stat({ etiqueta, rol, nota, compacto = false, children }) {
  return (
    <div className={estilos.stat} data-tono={rol} data-compacto={compacto || undefined}>
      <p className={estilos.etiqueta}>
        {rol && <Icono nombre={roles[rol].icono} tamano={18} />}
        {etiqueta}
      </p>
      <p className={estilos.valor}>{children}</p>
      {nota && <p className={estilos.nota}>{nota}</p>}
    </div>
  )
}
