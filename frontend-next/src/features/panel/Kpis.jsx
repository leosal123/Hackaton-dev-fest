import { useEffect, useState } from 'react'
import { formatearImporte } from '../../shared/format/moneda.js'
import { copiarCsv } from '../../shared/negocio/csv.js'
import { kpisHoy } from '../../shared/negocio/kpis.js'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Button } from '../../shared/ui/Button.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { Importe } from '../../shared/ui/Importe.jsx'
import { Stat } from '../../shared/ui/Stat.jsx'
import propios from './Panel.module.css'

export function Kpis({ panel, sello, ejemplo }) {
  const k = ejemplo ? kpisHoy(panel) : panel.kpis
  const clientes = Object.keys(panel.fiados).length
  const [copia, setCopia] = useState('')
  const numMovimientos = panel.movimientos.length

  useEffect(() => {
    if (!copia) return undefined
    const t = setTimeout(() => setCopia(''), 3000)
    return () => clearTimeout(t)
  }, [copia])

  const copiar = () => {
    copiarCsv(panel.movimientos).then(
      () => setCopia(`CSV copiado con ${numMovimientos} ${numMovimientos === 1 ? 'movimiento reciente' : 'movimientos recientes'}.`),
      () => setCopia('No se pudo copiar. Usa «Descargar CSV» en Movimientos.'),
    )
  }

  return (
    <section aria-labelledby="titulo-hoy" className={propios.bloque}>
      <div className={propios.bloqueCabecera}>
        <h2 id="titulo-hoy">Panel del dueño · Hoy</h2>
        <div className={propios.bloqueAcciones}>
          {sello && <Badge>{sello}</Badge>}
          <Button variante="secundario" onClick={copiar} disabled={numMovimientos === 0}>
            <Icono nombre="copiar" tamano={18} />
            Copiar CSV
          </Button>
        </div>
      </div>
      {k?.parcial && <Aviso tono="stock">Totales parciales de hoy. El historial anterior pudo haber perdido movimientos.</Aviso>}
      {k ? (
        <div className={propios.kpis}>
          <Stat compacto etiqueta="Ventas" nota={k.credito ? `${formatearImporte(k.credito)} al fiado` : k.parcial ? undefined : 'todo al contado'}>
            <Importe valor={k.ventas} />
          </Stat>
          <Stat compacto etiqueta="Gastos y compras" nota="salidas de caja">
            <Importe valor={k.gastos} />
          </Stat>
          <Stat compacto etiqueta="Ganancia estimada" rol="ganancia" nota="de lo vendido hoy">
            <Importe valor={k.margen} />
          </Stat>
          <Stat compacto etiqueta="Por cobrar" rol="fiado" nota={`${clientes} ${clientes === 1 ? 'cliente' : 'clientes'} con fiado`}>
            <Importe valor={k.por_cobrar} />
          </Stat>
        </div>
      ) : <Aviso tono="stock">Los totales de hoy no están disponibles.</Aviso>}
      <output className={propios.estadoCopia}>{copia}</output>
    </section>
  )
}
