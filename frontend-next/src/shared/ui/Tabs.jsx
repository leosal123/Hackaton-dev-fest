import { useId, useRef } from 'react'
import estilos from './Tabs.module.css'

export function Tabs({ etiqueta, valor, onCambio, opciones, children }) {
  const id = useId()
  const botones = useRef({})

  const mover = (evento) => {
    const actual = opciones.findIndex((opcion) => opcion.id === valor)
    const destino = {
      ArrowRight: actual + 1,
      ArrowLeft: actual - 1,
      Home: 0,
      End: opciones.length - 1,
    }[evento.key]
    if (destino === undefined) return
    evento.preventDefault()
    const opcion = opciones[(destino + opciones.length) % opciones.length]
    onCambio(opcion.id)
    botones.current[opcion.id]?.focus()
  }

  return (
    <div className={estilos.tabs}>
      <div className={estilos.lista} role="tablist" aria-label={etiqueta}>
        {opciones.map((opcion) => {
          const activa = opcion.id === valor
          return (
            <button
              key={opcion.id}
              ref={(nodo) => {
                botones.current[opcion.id] = nodo
              }}
              id={`${id}-${opcion.id}`}
              type="button"
              role="tab"
              className={estilos.tab}
              aria-selected={activa}
              aria-controls={`${id}-panel`}
              tabIndex={activa ? 0 : -1}
              onClick={() => onCambio(opcion.id)}
              onKeyDown={mover}
            >
              {opcion.etiqueta}
            </button>
          )
        })}
      </div>
      <div id={`${id}-panel`} role="tabpanel" aria-labelledby={`${id}-${valor}`} tabIndex={0}>
        {children}
      </div>
    </div>
  )
}
