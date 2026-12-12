import { Icono } from '../../shared/ui/Icono.jsx'
import { TextoChat } from '../../shared/ui/TextoChat.jsx'
import { ETAPAS, ULTIMO_PASO } from './etapas.js'
import estilos from './Telefono.module.css'

const HORA = '10:42'
const BARRAS = Array.from({ length: 16 }, (_, i) => i)
const LINEAS_BOLETA = Array.from({ length: 7 }, (_, i) => i)

function Entrada({ entrada }) {
  if (entrada.tipo === 'voz') {
    return (
      <div className={estilos.voz}>
        <span className={estilos.play} aria-hidden="true" />
        <span className={estilos.onda} aria-hidden="true">
          {BARRAS.map((i) => (
            <span key={i} className={estilos.barra} />
          ))}
        </span>
        <span className={estilos.duracion}>
          <span className={estilos.solo}>Nota de voz de 6 segundos, </span>
          {entrada.duracion}
        </span>
      </div>
    )
  }
  if (entrada.tipo === 'foto') {
    return (
      <div>
        <div className={estilos.boleta} aria-hidden="true">
          {LINEAS_BOLETA.map((i) => (
            <span key={i} className={estilos.lineaBoleta} />
          ))}
        </div>
        <span className={estilos.solo}>{entrada.descripcion}</span>
      </div>
    )
  }
  return <p>{entrada.texto}</p>
}

function estadoDelTelefono(paso) {
  if (paso === 0) return { icono: 'ok', texto: 'Mensaje enviado' }
  if (paso >= ULTIMO_PASO) return { icono: 'ok', texto: 'Respuesta recibida' }
  return { icono: 'curso', texto: `GemMype procesa: ${ETAPAS[paso].nombre}` }
}

export function Telefono({ escenario, paso }) {
  const { entrada, respuesta } = escenario
  const estado = estadoDelTelefono(paso)

  return (
    <section className={estilos.telefono} aria-label="Teléfono del dueño con WhatsApp (simulación)">
      <header className={estilos.cabecera}>
        <span className={estilos.avatar} aria-hidden="true">
          <Icono nombre="chispa" tamano={20} />
        </span>
        <span className={estilos.nombre}>
          <strong>GemMype</strong>
          <span>WhatsApp Business</span>
        </span>
      </header>
      <ul className={estilos.chat} aria-label="Conversación de WhatsApp">
        <li className={estilos.burbuja} data-lado="dueno" data-tipo={entrada.tipo}>
          <span className={estilos.solo}>Dueño: </span>
          <Entrada entrada={entrada} />
          <span className={estilos.hora}>{HORA}</span>
        </li>
        {paso >= ULTIMO_PASO && (
          <li className={estilos.burbuja} data-lado="bot">
            <span className={estilos.solo}>GemMype: </span>
            <p className={estilos.respuesta}>
              <TextoChat texto={respuesta.mensaje} />
            </p>
            {respuesta.botones.length > 0 && (
              <ul className={estilos.botones} aria-label="Botones de respuesta">
                {respuesta.botones.map((boton) => (
                  <li key={boton}>{boton}</li>
                ))}
              </ul>
            )}
            <span className={estilos.hora}>{HORA}</span>
          </li>
        )}
      </ul>
      <p className={estilos.pie}>
        <Icono nombre={estado.icono} tamano={16} />
        {estado.texto}
      </p>
    </section>
  )
}
