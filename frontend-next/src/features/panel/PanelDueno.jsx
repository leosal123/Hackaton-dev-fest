import { hora } from '../../shared/format/fecha.js'
import { Card } from '../../shared/ui/Card.jsx'
import { Fiados } from './Fiados.jsx'
import { Historial } from './Historial.jsx'
import { Inventario } from './Inventario.jsx'
import { Kpis } from './Kpis.jsx'
import propios from './Panel.module.css'
import { Resumen } from './Resumen.jsx'
import estilos from '../../shared/ui/Pagina.module.css'

export function PanelDueno({ panel, tienda, soloLectura = false, ejemplo = false, sello }) {
  return (
    <div className={propios.panelDueno}>
      <Kpis panel={panel} sello={sello} ejemplo={ejemplo} />
      {panel.alertas.length > 0 && (
        <Card rol="stock" aria-label="Alertas">
          <ul className={propios.alertas}>
            {panel.alertas.slice(0, 5).map((a) => (
              <li key={a.id}>
                <span className={estilos.suave}>{hora(a.ts)} · </span>
                {a.texto}
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Inventario panel={panel} tienda={tienda} soloLectura={soloLectura} />
      <Fiados panel={panel} tienda={tienda} soloLectura={soloLectura} />
      {ejemplo ? (
        <p className={estilos.suave}>
          Los movimientos del día aparecen aquí cuando una tienda real registra ventas. En el simulador no se guarda nada.
        </p>
      ) : (
        <>
          <Resumen panel={panel} />
          <Historial panel={panel} />
        </>
      )}
    </div>
  )
}
