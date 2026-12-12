import { Badge } from './Badge.jsx'
import estilos from './Pipeline.module.css'

const ESTADO = { ok: 'ok', error: 'descartada', omitido: 'omitido', en_curso: 'en_curso' }

export function Pipeline({ pasos, etiqueta = 'Recorrido por los agentes', vertical = false }) {
  return (
    <ol className={estilos.pipeline} aria-label={etiqueta} data-vertical={vertical || undefined}>
      {pasos.map((p) => (
        <li key={p.rol} className={estilos.paso} data-tono={p.rol} data-estado={p.estado}>
          <div className={estilos.cabeza}>
            <Badge rol={p.rol} />
            <Badge estado={ESTADO[p.estado]} />
          </div>
          <p>{p.detalle}</p>
          {p.herramientas?.length > 0 && (
            <ul className={estilos.herramientas}>
              {p.herramientas.map((h, i) => (
                <li key={i}>
                  <code>{h.nombre}</code> <span className={estilos.args}>{h.args}</span>
                </li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ol>
  )
}
