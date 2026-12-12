import { Link, Navigate, useSearchParams } from 'react-router'
import { usePanel } from '../../shared/api/consultas.js'
import { hace } from '../../shared/format/fecha.js'
import { pasosDeTraza } from '../../shared/negocio/pipeline.js'
import { tiendaElegida } from '../../shared/sesion/almacen.js'
import { useSesion } from '../../shared/sesion/SesionContext.jsx'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import { Empty } from '../../shared/ui/Empty.jsx'
import { Pipeline } from '../../shared/ui/Pipeline.jsx'
import estilos from '../../shared/ui/Pagina.module.css'

export function Component() {
  const { tipo } = useSesion()
  const [parametros] = useSearchParams()
  const tienda = tiendaElegida(parametros.get('tienda') || undefined)
  if (!tipo) return <Navigate to="/entrar" replace />
  if (tipo === 'equipo' && !tienda) {
    return (
      <div className={estilos.pagina}>
        <h1>Agentes</h1>
        <Empty icono="agentes" titulo="Elige una tienda">
          <p>
            Abre una tienda desde <Link to="/tiendas">Tiendas</Link> y toca «Ver agentes», o prueba el{' '}
            <Link to="/simulador">simulador</Link> para verlos trabajar con tu propio mensaje.
          </p>
        </Empty>
      </div>
    )
  }
  return <Agentes tienda={tipo === 'equipo' ? tienda : undefined} />
}

function Agentes({ tienda }) {
  const { data: panel, isPending, error } = usePanel(tienda)
  if (isPending) return <output>Cargando…</output>
  if (!panel) return <Aviso tono="stock" icono="error" role="alert">{error?.message}</Aviso>
  const trazas = panel.vacio ? [] : panel.traza

  return (
    <div className={estilos.pagina}>
      <header className={estilos.encabezado}>
        <div>
          <h1>Agentes</h1>
          <p className={estilos.subtitulo}>
            Así procesaron los últimos mensajes de {panel.vacio ? 'esta tienda' : panel.perfil.nombre || 'la tienda'}.
          </p>
        </div>
        <Link className={estilos.enlaceBloque} to={tienda ? `/panel?tienda=${encodeURIComponent(tienda)}` : '/panel'}>← Volver al panel</Link>
      </header>
      {trazas.length === 0 ? (
        <Empty icono="agentes" titulo="Aún no hay mensajes procesados" />
      ) : (
        trazas.map((t, i) => (
          <Card key={t.id} as="article" aria-label={`Mensaje ${hace(t.ts)}`}>
            <div className={estilos.encabezado}>
              <h2>{i === 0 ? 'Último mensaje' : `Mensaje ${hace(t.ts)}`}</h2>
              <span className={estilos.suave}>
                {t.origen} · intención: {t.intencion || '—'} · {t.ms} ms · {hace(t.ts)}
              </span>
            </div>
            <Pipeline pasos={pasosDeTraza(t)} />
          </Card>
        ))
      )}
    </div>
  )
}
