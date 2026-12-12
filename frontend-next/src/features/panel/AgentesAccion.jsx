import { Card } from '../../shared/ui/Card.jsx'
import { Pipeline } from '../../shared/ui/Pipeline.jsx'
import estilos from '../../shared/ui/Pagina.module.css'
import propios from './Panel.module.css'

export function AgentesAccion({ pasos, detalle, vacio, pendiente = false, pie }) {
  return (
    <section className={propios.bloque} aria-labelledby="titulo-agentes-accion" aria-busy={pendiente}>
      <h2 id="titulo-agentes-accion">Agentes en acción</h2>
      {pendiente ? (
        <output className={estilos.suave}>Los agentes están leyendo el mensaje…</output>
      ) : pasos ? (
        <>
          {detalle && <p className={estilos.suave}>{detalle}</p>}
          <Pipeline pasos={pasos} vertical />
        </>
      ) : (
        <p className={propios.vacioBloque}>{vacio}</p>
      )}
      {pie}
    </section>
  )
}

export function ComoProbarlo({ pasos }) {
  return (
    <Card aria-labelledby="titulo-como-probarlo">
      <h2 id="titulo-como-probarlo">Cómo probarlo</h2>
      <ol className={propios.pasosPrueba}>
        {pasos.map((paso) => (
          <li key={paso}>{paso}</li>
        ))}
      </ol>
    </Card>
  )
}
