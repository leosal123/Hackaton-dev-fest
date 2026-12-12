import estilos from './Inicio.module.css'

export function ConCursiva({ texto }) {
  return texto.split('*').map((trozo, i) =>
    i % 2 === 1 ? (
      <em key={i} className={estilos.cursiva}>
        {trozo}
      </em>
    ) : (
      trozo
    ),
  )
}
