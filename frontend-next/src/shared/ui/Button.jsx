import estilos from './Button.module.css'

export function Button({ as: Elemento = 'button', variante = 'primario', ocupado = false, children, ...resto }) {
  const propios = Elemento === 'button' ? { type: 'button', disabled: ocupado } : {}

  return (
    <Elemento
      className={estilos.boton}
      data-variante={variante}
      aria-busy={ocupado || undefined}
      {...propios}
      {...resto}
    >
      {children}
    </Elemento>
  )
}
