import { Link, Navigate, useSearchParams } from 'react-router'
import { usePanel } from '../../shared/api/consultas.js'
import { hace } from '../../shared/format/fecha.js'
import { pasosDeTraza } from '../../shared/negocio/pipeline.js'
import { tiendaElegida } from '../../shared/sesion/almacen.js'
import { useSesion } from '../../shared/sesion/SesionContext.jsx'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Empty } from '../../shared/ui/Empty.jsx'
import { Marca } from '../../shared/ui/Marca.jsx'
import estilos from '../../shared/ui/Pagina.module.css'
import { AgentesAccion, ComoProbarlo } from './AgentesAccion.jsx'
import { Chat, ordenarChat } from './Chat.jsx'
import { PanelDueno } from './PanelDueno.jsx'
import propios from './Panel.module.css'
import { Tablero } from './Tablero.jsx'

function textoConversacion(panel) {
  const canal = panel.simulada ? 'conversación de ejemplo' : 'WhatsApp'
  return panel.telefono ? `${panel.telefono} · ${canal}` : canal
}

const COMO_PROBARLO = [
  'Abre WhatsApp y escríbele a GemMype, por ejemplo: «Vendí 2 leches y 1 arroz».',
  'Mira aquí cómo trabajó cada agente: el Orquestador propone, el Validador revisa y Persistencia guarda.',
  'Revisa el panel: las ventas, los fiados y el stock se actualizan solos.',
]

export function Component() {
  const { tipo } = useSesion()
  const [parametros] = useSearchParams()
  const tienda = tiendaElegida(parametros.get('tienda') || undefined)

  if (!tipo) return <Navigate to="/entrar" replace />
  if (tipo === 'equipo' && !tienda) return <Navigate to="/tiendas" replace />
  return <Panel tienda={tipo === 'equipo' ? tienda : undefined} />
}

function Panel({ tienda }) {
  const { data: panel, error, isPending, isPlaceholderData, dataUpdatedAt, isError } = usePanel(tienda)

  if (isPending) return <output>Cargando la tienda…</output>
  if (!panel) return <Aviso tono="stock" icono="error" role="alert">{error?.message ?? 'No se pudo cargar.'}</Aviso>
  if (panel.vacio) {
    return (
      <Empty icono="tienda" titulo="Aún no hay datos en esta tienda">
        <p>Cuando el dueño envíe su primer mensaje por WhatsApp, aquí aparecerán sus cuentas.</p>
      </Empty>
    )
  }

  const { perfil } = panel
  const ultima = panel.traza?.[0]
  const enlaceAgentes = tienda ? `/agentes?tienda=${encodeURIComponent(tienda)}` : '/agentes'

  return (
    <div className={estilos.pagina}>
      <header className={propios.cabecera}>
        <Marca tamano={44} />
        <div className={propios.cabeceraTexto}>
          <h1>{perfil.nombre || 'Mi tienda'}</h1>
          <div className={propios.chips}>
            <Badge>{perfil.rubro_nombre || perfil.rubro || 'Negocio'}</Badge>
            <Badge>Actualizado {hace(dataUpdatedAt)}</Badge>
            {panel.simulada && <Badge estado="propuesta">Tienda de ejemplo</Badge>}
          </div>
        </div>
        <div className={propios.enlaces}>
          {panel.modo === 'admin' && <Link to="/tiendas">← Todas las tiendas</Link>}
          <Link to={enlaceAgentes}>Ver agentes</Link>
        </div>
      </header>
      {isError && <Aviso tono="stock">Sin conexión con el servidor: mostrando los últimos datos guardados.</Aviso>}
      {isPlaceholderData && <Aviso>Mostrando datos guardados…</Aviso>}
      {perfil.etapa !== 'listo' && <Aviso tono="fiado">Este negocio todavía está completando su registro.</Aviso>}
      <Tablero
        chat={
          <Chat
            mensajes={ordenarChat(panel.chat)}
            enLinea={!isError}
            subtitulo={textoConversacion(panel)}
            vacio="Todavía no hay mensajes. Cuando el dueño escriba por WhatsApp, la conversación aparece aquí."
            pie={
              <p className={propios.chatPie}>
                Esta conversación ocurre en WhatsApp: aquí solo la lees. Para probar mensajes sin guardar nada, abre el{' '}
                <Link to="/simulador">simulador</Link>.
              </p>
            }
          />
        }
        agentes={
          <>
            <AgentesAccion
              pasos={ultima ? pasosDeTraza(ultima) : null}
              detalle={ultima ? `${ultima.origen} · intención: ${ultima.intencion || '—'} · ${ultima.ms} ms · ${hace(ultima.ts)}` : null}
              vacio="Aún no hay mensajes procesados. Cuando el dueño escriba, verás aquí qué hizo cada agente."
              pie={ultima ? <Link className={propios.enlaceBloque} to={enlaceAgentes}>Ver los últimos mensajes</Link> : null}
            />
            <ComoProbarlo pasos={COMO_PROBARLO} />
          </>
        }
        resumen={<PanelDueno panel={panel} tienda={tienda} />}
      />
    </div>
  )
}
