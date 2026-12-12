import { Icono } from '../../shared/ui/Icono.jsx'
import { Marca } from '../../shared/ui/Marca.jsx'
import { DESCRIPCION_TELEFONO, ONDA } from './datos.js'
import estilos from './Inicio.module.css'

export function Telefono() {
  return (
    <div className={estilos.telefonoCaja}>
      <p className="solo-lectores">{DESCRIPCION_TELEFONO}</p>
      <div className={estilos.telefono} aria-hidden="true">
        <div className={estilos.telCabecera}>
          <Marca tamano={32} />
          <p className={estilos.telTitulo}>
            <strong>GemMype</strong> · en línea
          </p>
        </div>

        <div className={estilos.telCuerpo}>
          <div className={`${estilos.msg} ${estilos.msgDueno} ${estilos.msgVoz}`}>
            <span className={estilos.play}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">
                <path d="M8 5v14l11-7z" />
              </svg>
            </span>
            <svg className={estilos.onda} viewBox="0 0 100 24" aria-hidden="true" focusable="false">
              {ONDA.map((alto, i) => (
                <rect key={i} x={i * 4.1} y={(24 - alto) / 2} width="2.6" height={alto} rx="1.3" fill="currentColor" />
              ))}
            </svg>
            <span className={estilos.duracion}>0:07</span>
          </div>

          <div className={`${estilos.msg} ${estilos.tarjeta}`}>
            <p className={estilos.tarjetaTitulo}>✓ Venta registrada</p>
            <p>2 gaseosas y 1 pan</p>
            <p className={estilos.tarjetaPie}>
              <span>Al contado</span>
              <strong>S/ 9.00</strong>
            </p>
          </div>

          <div className={`${estilos.msg} ${estilos.msgBot}`}>¿Algo más que anotar?</div>
        </div>

        <div className={estilos.telBarra}>
          <span className={estilos.telCampo}>Mensaje</span>
          <span className={estilos.telMic}>
            <Icono nombre="microfono" tamano={18} />
          </span>
        </div>
      </div>
    </div>
  )
}
