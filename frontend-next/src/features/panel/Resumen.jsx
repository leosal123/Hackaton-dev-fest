import { formatearImporte } from '../../shared/format/moneda.js'
import { ventasPorHora, ventasPorProducto } from '../../shared/negocio/kpis.js'
import { Barra } from '../../shared/ui/Barra.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import estilos from '../../shared/ui/Pagina.module.css'
import propios from './Panel.module.css'

export function Resumen({ panel }) {
  const porHora = ventasPorHora(panel)
  const porProducto = ventasPorProducto(panel)
  const maxHora = Math.max(1, ...porHora.map((h) => h.monto))
  const maxProducto = Math.max(1, ...porProducto.map((p) => p.monto))

  return (
    <>
      <Card aria-labelledby="titulo-horas">
        <h2 id="titulo-horas">Ventas por hora</h2>
        {porHora.length === 0 ? (
          <p className={estilos.suave}>Todavía no hay ventas hoy.</p>
        ) : (
          <ul className={propios.barras}>
            {porHora.map((h) => (
              <Fila key={h.hora} etiqueta={`${String(h.hora).padStart(2, '0')}:00`} monto={h.monto} max={maxHora} />
            ))}
          </ul>
        )}
      </Card>
      <Card aria-labelledby="titulo-productos">
        <h2 id="titulo-productos">Lo más vendido hoy</h2>
        {porProducto.length === 0 ? (
          <p className={estilos.suave}>Todavía no hay ventas de productos del inventario.</p>
        ) : (
          <ul className={propios.barras}>
            {porProducto.map((p) => (
              <Fila key={p.clave} etiqueta={p.nombre} monto={p.monto} max={maxProducto} tono="ganancia" />
            ))}
          </ul>
        )}
      </Card>
    </>
  )
}

function Fila({ etiqueta, monto, max, tono }) {
  return (
    <li className={propios.barra}>
      <span>{etiqueta}</span>
      <Barra valor={monto / max} tono={tono} />
      <span className={propios.cifra}>{formatearImporte(monto)}</span>
    </li>
  )
}
