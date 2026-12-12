import { fecha, hora } from '../../shared/format/fecha.js'
import { formatearImporte } from '../../shared/format/moneda.js'
import { descargarCsv } from '../../shared/negocio/csv.js'
import { Button } from '../../shared/ui/Button.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import estilos from '../../shared/ui/Pagina.module.css'

const TIPOS = { venta: 'Venta', fiado: 'Fiado', gasto: 'Gasto', compra: 'Compra', abono: 'Abono', ajuste: 'Ajuste' }
const LIMITE_TABLA = 25

export function Historial({ panel }) {
  const movimientos = panel.movimientos
  return (
    <Card aria-labelledby="titulo-historial">
      <div className={estilos.encabezado}>
        <h2 id="titulo-historial">Movimientos</h2>
        {movimientos.length > 0 && (
          <Button variante="secundario" onClick={() => descargarCsv(movimientos)}>
            Descargar CSV
          </Button>
        )}
      </div>
      {movimientos.length === 0 ? (
        <p className={estilos.suave}>Aún no hay movimientos.</p>
      ) : (
        <>
          <p className={estilos.suave}>
            {movimientos.length > LIMITE_TABLA && `La tabla muestra los ${LIMITE_TABLA} más recientes. `}
            {movimientos.length === 1 ? 'El CSV incluye 1 movimiento reciente.' : `El CSV incluye ${movimientos.length} movimientos recientes.`}
          </p>
          <div className={estilos.desplazable}>
            <table className={estilos.tabla}>
              <thead>
                <tr>
                  <th scope="col">Cuándo</th>
                  <th scope="col">Detalle</th>
                  <th scope="col" className={estilos.num}>Monto</th>
                </tr>
              </thead>
              <tbody>
                {movimientos.slice(0, LIMITE_TABLA).map((m) => (
                  <tr key={m.id}>
                    <td className={estilos.suave}>
                      {hora(m.ts)}
                      <div>{fecha(m.ts)}</div>
                    </td>
                    <td>
                      <strong>{TIPOS[m.tipo] ?? m.tipo}</strong> · {m.descripcion}
                      {m.cliente && <span className={estilos.suave}> ({m.cliente})</span>}
                    </td>
                    <td className={estilos.num}>{formatearImporte(m.monto)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Card>
  )
}
