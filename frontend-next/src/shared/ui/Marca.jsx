import estilos from './Marca.module.css'

export function Marca({ tamano = 28 }) {
  return (
    <span className={estilos.placa}>
      <svg width={tamano} height={tamano} viewBox="160 170 704 700" aria-hidden="true" focusable="false">
        <path fill="#0F3D38" d="M330 184H680C780 184 848 262 848 360V580C848 680 780 756 680 756H452L316 842C300 852 288 846 288 830V740C220 720 176 660 176 580V360C176 262 240 184 330 184Z" />
        <path fill="#E6FFF1" d="M492 251H616L552 324H424Z" />
        <path fill="#7FEBBB" d="M628 260L704 320H572Z" />
        <path fill="#B8F5D6" d="M404 335H540L480 440H316Z" />
        <path fill="#7FEBBB" d="M316 460H476L520 664Z" />
        <path fill="#42D99C" d="M572 335H704L764 440L536 668L496 452Z" />
        <path fill="#22BA80" d="M588 452H756L548 648Z" />
      </svg>
    </span>
  )
}
