import estilos from './Barra.module.css'

export function Barra({ valor, tono }) {
  const paso = Math.max(0, Math.min(10, Math.round(valor * 10)))
  return (
    <span className={estilos.pista} aria-hidden="true">
      <span className={estilos.relleno} data-paso={paso} data-tono={tono} />
    </span>
  )
}
