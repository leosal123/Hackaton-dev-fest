import { Badge } from '../../shared/ui/Badge.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { VERIFICACIONES_WEBHOOK } from './etapas.js'
import estilos from './Demo.module.css'

const ETIQUETA_VEREDICTO = {
  aceptada: { estado: 'aceptada' },
  descartada: { estado: 'descartada' },
  propuesta: { estado: 'propuesta', texto: 'Pide confirmación' },
}

function Detalle({ titulo, children }) {
  return (
    <div className={estilos.detalle}>
      <h3>{titulo}</h3>
      {children}
    </div>
  )
}

export function DetalleEtapa({ etapa, escenario }) {
  const { entrada, percepcion, orquestador, validador, persistencia, respuesta } = escenario

  switch (etapa.id) {
    case 'whatsapp':
      return (
        <Detalle titulo="Qué entra">
          <p>
            El dueño escribe al número de WhatsApp Business de GemMype con texto, nota de voz o foto. Ahora envía{' '}
            {entrada.resumen}.
          </p>
        </Detalle>
      )
    case 'webhook':
      return (
        <Detalle titulo="Qué comprueba el backend">
          <p>
            Meta (WhatsApp Cloud API) envía un POST a <code>/webhook/whatsapp</code>. Tipo de mensaje:{' '}
            <code>{entrada.tipoMensaje}</code>.
          </p>
          <ul className={estilos.lista}>
            {VERIFICACIONES_WEBHOOK.map((texto) => (
              <li key={texto}>
                <Icono nombre="ok" tamano={18} />
                <span>{texto}</span>
              </li>
            ))}
          </ul>
        </Detalle>
      )
    case 'percepcion':
      return (
        <Detalle titulo="Qué ve Percepción">
          <p>
            <Badge estado={percepcion.estado} /> {percepcion.que}
          </p>
          <div>
            <p className={estilos.rotulo}>{percepcion.etiqueta}</p>
            <p className={estilos.cita}>{percepcion.resultado.join('\n')}</p>
          </div>
        </Detalle>
      )
    case 'orquestador':
      return (
        <Detalle titulo="Qué propone el Orquestador">
          <p>{orquestador.nota}</p>
          <ul className={estilos.lista}>
            {orquestador.llamadas.map((llamada) => (
              <li key={`${llamada.nombre}-${llamada.args}`} data-bloque="">
                <Badge estado="propuesta" />
                <span>
                  <code>{llamada.nombre}</code>
                  <span className={estilos.args}>({llamada.args})</span>
                </span>
              </li>
            ))}
          </ul>
        </Detalle>
      )
    case 'validador':
      return (
        <Detalle titulo="Qué decide el Validador">
          <p>
            <code>validar()</code> es una función determinista, sin IA: comprueba que el producto exista, que haya stock,
            que los montos sean válidos y que el cliente tenga deuda. Lo que no cuadra se descarta.
          </p>
          <ul className={estilos.lista}>
            {validador.revisiones.map((revision) => {
              const { estado, texto } = ETIQUETA_VEREDICTO[revision.veredicto]
              return (
                <li key={revision.nombre} data-bloque="">
                  <Badge estado={estado}>{texto}</Badge>
                  <span>
                    <code>{revision.nombre}</code>
                    <span className={estilos.args}>{revision.motivo}</span>
                  </span>
                </li>
              )
            })}
          </ul>
        </Detalle>
      )
    case 'persistencia':
      return (
        <Detalle titulo="Qué se guarda">
          <p>
            <Badge estado={persistencia.estado}>{persistencia.estado === 'ok' ? 'Guardado' : 'Sin cambios'}</Badge>{' '}
            {persistencia.que}
          </p>
          {persistencia.escrituras.length > 0 && (
            <ul className={estilos.lista}>
              {persistencia.escrituras.map((linea) => (
                <li key={linea}>
                  <Icono nombre="archivo" tamano={18} />
                  <span>{linea}</span>
                </li>
              ))}
            </ul>
          )}
        </Detalle>
      )
    default:
      return (
        <Detalle titulo="Qué recibe el dueño">
          <p>
            La respuesta vuelve por la API de WhatsApp y aparece en el teléfono. Panel en vivo: {respuesta.panel} El panel
            consulta cada 2,5 segundos.
          </p>
        </Detalle>
      )
  }
}
