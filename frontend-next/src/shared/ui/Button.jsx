import estilos from './Button.module.css'

export function Button({ as: Elemento = 'button', variante = 'primario', tamano, ocupado = false, children, ...resto }) {
  const propios = Elemento === 'button' ? { type: 'button', disabled: ocupado } : {}

  return (
    <Elemento
      className={estilos.boton}
      data-variante={variante}
      data-tamano={tamano}
      aria-busy={ocupado || undefined}
      {...propios}
      {...resto}
    >
      {children}
    </Elemento>
  )
}
