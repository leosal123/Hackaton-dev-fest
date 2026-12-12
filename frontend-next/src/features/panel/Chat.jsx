import { useEffect, useRef } from 'react'
import { hora } from '../../shared/format/fecha.js'
import { Marca } from '../../shared/ui/Marca.jsx'
import { TextoChat } from '../../shared/ui/TextoChat.jsx'
import propios from './Panel.module.css'

export function Chat({ mensajes, enLinea = true, vacio, pie, subtitulo }) {
  const lista = useRef(null)
  useEffect(() => {
    const nodo = lista.current
    if (nodo) nodo.scrollTop = nodo.scrollHeight
  }, [mensajes])

  return (
    <section className={propios.chat} aria-labelledby="titulo-chat">
      <header className={propios.chatCabecera}>
        <Marca tamano={32} />
        <div>
          <h2 id="titulo-chat">GemMype · Asistente</h2>
          <p className={propios.chatEstado} data-en-linea={enLinea || undefined}>
            {enLinea ? 'en línea' : 'sin conexión'}
          </p>
          {subtitulo && <p className={propios.chatEstado}>{subtitulo}</p>}
        </div>
      </header>
      {mensajes.length === 0 ? (
        <p className={propios.chatVacio}>{vacio}</p>
      ) : (
        <ol ref={lista} className={propios.mensajes} aria-label="Mensajes, del más antiguo al más reciente">
          {mensajes.map((m) => (
            <li key={m.id} className={propios.mensaje} data-rol={m.rol}>
              <span className="solo-lectores">{m.rol === 'dueno' ? 'Dueño:' : 'GemMype:'}</span>
              {m.pendiente ? <output>Pensando…</output> : <TextoChat texto={m.texto} />}
              {(m.ts || (m.tipo && m.tipo !== 'texto')) && (
                <span className={propios.hora}>
                  {m.tipo && m.tipo !== 'texto' && `${m.tipo}${m.ts ? ' · ' : ''}`}
                  {m.ts ? hora(m.ts) : null}
                </span>
              )}
            </li>
          ))}
        </ol>
      )}
      {pie}
    </section>
  )
}

export const ordenarChat = (chat) =>
  [...chat].sort((a, b) => a.ts - b.ts).map((m) => ({ ...m, rol: m.rol === 'dueno' ? 'dueno' : 'bot' }))
