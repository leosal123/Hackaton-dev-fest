import { estadoDeEjecucion } from '../../shared/api/ejecuciones.js'
import { hace } from '../../shared/format/fecha.js'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import pagina from '../../shared/ui/Pagina.module.css'
import estilos from './Agentes.module.css'

const MOTIVOS = {
  fuera_de_catalogo: 'fuera de catálogo',
  cantidad_invalida: 'cantidad inválida',
  monto_invalido: 'monto inválido',
  datos_incompletos: 'datos incompletos',
  herramienta_desconocida: 'herramienta desconocida',
  limite_excedido: 'límite excedido',
}

function Medidas({ paso }) {
  const tokens = paso.tokens ? `${paso.tokens.entrada}/${paso.tokens.salida}` : '—'
  return (
    <p className={estilos.medidas}>
      <span>Modelo <strong>{paso.modelo ?? '—'}</strong></span>
      <span>{paso.estado === 'en_curso' ? '— ms' : `${paso.ms} ms`}</span>
      <span>{tokens} tokens</span>
    </p>
  )
}

function Herramientas({ paso }) {
  if (paso.herramientas.length === 0) return null
  const titulo = paso.agente === 'orquestador' ? 'Herramientas propuestas' : 'Herramientas revisadas'
  return (
    <ul className={estilos.herramientas} aria-label={titulo}>
      {paso.herramientas.map((herramienta, indice) => (
        <li key={`${herramienta.nombre}-${indice}`}>
          <Badge estado={herramienta.estado} />
          <code>{herramienta.nombre}</code>
          {herramienta.motivo ? <span className={estilos.motivo}>{MOTIVOS[herramienta.motivo] ?? herramienta.motivo}</span> : null}
        </li>
      ))}
    </ul>
  )
}

export function FlujoEjecucion({ ejecucion, enVivo }) {
  const estado = estadoDeEjecucion(ejecucion, enVivo)
  const total = ejecucion.tokens ? `${ejecucion.tokens.entrada}/${ejecucion.tokens.salida} tokens` : null

  return (
    <Card as="article" aria-label={`Ejecución ${ejecucion.entrada || ejecucion.id}`} aria-busy={estado === 'en_curso'}>
      <div className={pagina.encabezado}>
        <h2>{ejecucion.entrada || 'Ejecución'}</h2>
        <span className={pagina.suave}>
          {hace(ejecucion.ts)}
          {ejecucion.ms != null ? ` · ${ejecucion.ms} ms` : ''}
          {total ? ` · ${total}` : ''}
        </span>
        <Badge estado={estado} />
      </div>
      <ol className={estilos.flujo} aria-label="Recorrido de la ejecución">
        <li className={estilos.nodo} data-paso="entrada">
          <div className={estilos.cabeza}>
            <strong>Entrada</strong>
          </div>
          <p>{ejecucion.entrada || 'Mensaje recibido'}</p>
        </li>
        {ejecucion.pasos.map((paso) => (
          <li key={`${paso.paso}-${paso.estado}`} className={estilos.nodo} data-tono={paso.agente} data-estado={paso.estado} data-paso={paso.agente}>
            <div className={estilos.cabeza}>
              <Badge rol={paso.agente} />
              <Badge estado={paso.estado} />
            </div>
            <Medidas paso={paso} />
            {paso.resumen ? <p>{paso.resumen}</p> : null}
            <Herramientas paso={paso} />
          </li>
        ))}
      </ol>
    </Card>
  )
}
