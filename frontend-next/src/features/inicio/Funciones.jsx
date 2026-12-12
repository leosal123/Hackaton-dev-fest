import { useState } from 'react'
import { Icono } from '../../shared/ui/Icono.jsx'
import { Tabs } from '../../shared/ui/Tabs.jsx'
import { ConCursiva } from './Cursiva.jsx'
import { FUNCIONES, ONDA } from './datos.js'
import estilos from './Inicio.module.css'

function Mensaje({ m }) {
  if (m.voz) {
    return (
      <div className={`${estilos.burbuja} ${estilos.burbujaDueno} ${estilos.burbujaVoz}`}>
        <span className={estilos.play}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">
            <path d="M8 5v14l11-7z" />
          </svg>
        </span>
        <span className="solo-lectores">Nota de voz</span>
        <svg className={estilos.onda} viewBox="0 0 100 24" aria-hidden="true" focusable="false">
          {ONDA.map((alto, i) => (
            <rect key={i} x={i * 4.1} y={(24 - alto) / 2} width="2.6" height={alto} rx="1.3" fill="currentColor" />
          ))}
        </svg>
        <span className={estilos.duracion}>{m.voz}</span>
      </div>
    )
  }
  const lado = m.de === 'dueno' ? estilos.burbujaDueno : estilos.burbujaBot
  if (m.titulo) {
    return (
      <div className={`${estilos.burbuja} ${lado} ${estilos.burbujaTarjeta}`}>
        <p className={estilos.tarjetaTitulo}>{m.titulo}</p>
        <p>{m.texto}</p>
        {m.pie ? (
          <p className={estilos.tarjetaPie}>
            <span>{m.pie[0]}</span>
            <strong>{m.pie[1]}</strong>
          </p>
        ) : null}
      </div>
    )
  }
  return <p className={`${estilos.burbuja} ${lado}`}>{m.texto}</p>
}

function Ejemplo({ funcion }) {
  const { chat, lista } = funcion
  return (
    <div className={estilos.mock}>
      <div className={estilos.mockCabecera}>
        <span>GemMype · en línea</span>
        <span className={estilos.mockSello}>Ejemplo</span>
      </div>
      <div className={estilos.mockChat}>
        {chat.map((m, i) => (
          <Mensaje key={i} m={m} />
        ))}
      </div>
      {lista ? (
        <div className={estilos.mockLista}>
          <p className={estilos.mockListaTitulo}>{lista.titulo}</p>
          <ul>
            {lista.filas.map((fila) => (
              <li key={fila.nombre}>
                <span>{fila.nombre}</span>
                <span className={estilos.mockValor}>
                  {fila.alerta ? (
                    <span className={estilos.alerta}>
                      <Icono nombre="aviso" tamano={14} />
                      Stock bajo
                    </span>
                  ) : null}
                  <strong>{fila.valor}</strong>
                </span>
              </li>
            ))}
          </ul>
          {lista.pie ? (
            <p className={estilos.tarjetaPie}>
              <span>{lista.pie[0]}</span>
              <strong>{lista.pie[1]}</strong>
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}

export function Funciones() {
  const [activa, setActiva] = useState(FUNCIONES[0].id)
  const funcion = FUNCIONES.find((f) => f.id === activa) ?? FUNCIONES[0]
  const opciones = FUNCIONES.map(({ id, etiqueta }) => ({ id, etiqueta }))

  return (
    <section id="que-hace" aria-labelledby="titulo-funciones" className={estilos.seccion}>
      <div className={estilos.interior}>
        <div className={estilos.encabezado}>
          <h2 id="titulo-funciones" className={estilos.titulo2}>
            <ConCursiva texto="Todo lo que tu negocio necesita, *en un solo WhatsApp*" />
          </h2>
          <p className={estilos.lead}>
            Anota, avisa y cuenta por ti. Elige una función y mira cómo se ve la conversación.
          </p>
        </div>

        <div className={estilos.tabsCaja}>
          <Tabs etiqueta="Funciones de GemMype" valor={activa} onCambio={setActiva} opciones={opciones}>
            <div className={estilos.funcion}>
              <div className={estilos.funcionTexto}>
                <h3 className={estilos.titulo3}>
                  <ConCursiva texto={funcion.titulo} />
                </h3>
                <p className={estilos.funcionBajada}>{funcion.texto}</p>
                <ul className={estilos.items}>
                  {funcion.items.map((item) => (
                    <li key={item.titulo} data-tono={item.tono}>
                      <span className={estilos.itemIcono}>
                        <Icono nombre={item.icono} tamano={22} />
                      </span>
                      <div>
                        <strong>{item.titulo}</strong>
                        <p>{item.texto}</p>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
              <Ejemplo funcion={funcion} />
            </div>
          </Tabs>
        </div>
      </div>
    </section>
  )
}
