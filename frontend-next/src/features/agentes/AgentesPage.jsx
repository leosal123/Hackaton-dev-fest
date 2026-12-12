import { Link, Navigate, useSearchParams } from 'react-router'
import { usePanel } from '../../shared/api/consultas.js'
import { useEjecuciones } from '../../shared/api/ejecuciones.js'
import { useEnVivo } from '../../shared/api/enVivo.js'
import { tiendaElegida } from '../../shared/sesion/almacen.js'
import { useSesion } from '../../shared/sesion/SesionContext.jsx'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Empty } from '../../shared/ui/Empty.jsx'
import estilos from '../../shared/ui/Pagina.module.css'
import { FlujoEjecucion } from './FlujoEjecucion.jsx'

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
  const ejecuciones = useEjecuciones()
  const enVivo = useEnVivo()
  const nombre = panel && !panel.vacio ? panel.perfil.nombre || 'la tienda' : 'esta tienda'

  return (
    <div className={estilos.pagina}>
      <header className={estilos.encabezado}>
        <div>
          <h1>Agentes</h1>
          <p className={estilos.subtitulo}>Ejecuciones en vivo de {nombre}.</p>
        </div>
        <div className={estilos.encabezado}>
          <Badge estado={enVivo ? 'ok' : 'en_curso'}>{enVivo ? 'En vivo' : 'Reconectando'}</Badge>
          <Link className={estilos.enlaceBloque} to={tienda ? `/panel?tienda=${encodeURIComponent(tienda)}` : '/panel'}>← Volver al panel</Link>
        </div>
      </header>
      {error && ejecuciones.length === 0 ? (
        <Aviso tono="stock" icono="error" role="alert">{error.message}</Aviso>
      ) : ejecuciones.length === 0 ? (
        <Empty icono="agentes" titulo={enVivo ? 'Aún no hay ejecuciones' : 'Conectando con los agentes'}>
          {isPending ? <output>Cargando…</output> : <p>El historial reciente aparece al conectar con los eventos de la tienda.</p>}
        </Empty>
      ) : (
        ejecuciones.map((ejecucion) => <FlujoEjecucion key={ejecucion.id} ejecucion={ejecucion} enVivo={enVivo} />)
      )}
    </div>
  )
}
