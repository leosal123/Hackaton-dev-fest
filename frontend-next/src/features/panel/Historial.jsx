import { fecha, hora } from '../../shared/format/fecha.js'
import { formatearImporte } from '../../shared/format/moneda.js'
import { descargarCsv } from '../../shared/negocio/csv.js'
import { Button } from '../../shared/ui/Button.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import estilos from '../../shared/ui/Pagina.module.css'

const TIPOS = { venta: 'Venta', fiado: 'Fiado', gasto: 'Gasto', compra: 'Compra', abono: 'Abono', ajuste: 'Ajuste' }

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
              {movimientos.slice(0, 25).map((m) => (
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
      )}
    </Card>
  )
}
