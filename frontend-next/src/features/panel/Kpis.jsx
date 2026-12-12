import { useEffect, useState } from 'react'
import { formatearImporte } from '../../shared/format/moneda.js'
import { copiarCsv } from '../../shared/negocio/csv.js'
import { kpisHoy } from '../../shared/negocio/kpis.js'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Button } from '../../shared/ui/Button.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { Importe } from '../../shared/ui/Importe.jsx'
import { Stat } from '../../shared/ui/Stat.jsx'
import propios from './Panel.module.css'

export function Kpis({ panel, sello }) {
  const k = kpisHoy(panel)
  const [copia, setCopia] = useState('')
  const hayMovimientos = panel.movimientos.length > 0

  useEffect(() => {
    if (!copia) return undefined
    const t = setTimeout(() => setCopia(''), 3000)
    return () => clearTimeout(t)
  }, [copia])

  const copiar = () => {
    copiarCsv(panel.movimientos).then(
      () => setCopia('Copiado. Pégalo en Excel o en una hoja de cálculo.'),
      () => setCopia('No se pudo copiar. Usa «Descargar CSV» en Movimientos.'),
    )
  }

  return (
    <section aria-labelledby="titulo-hoy" className={propios.bloque}>
      <div className={propios.bloqueCabecera}>
        <h2 id="titulo-hoy">Panel del dueño · Hoy</h2>
        <div className={propios.bloqueAcciones}>
          {sello && <Badge>{sello}</Badge>}
          <Button variante="secundario" onClick={copiar} disabled={!hayMovimientos}>
            <Icono nombre="copiar" tamano={18} />
            Copiar CSV
          </Button>
        </div>
      </div>
      <div className={propios.kpis}>
        <Stat compacto etiqueta="Ventas" nota={k.credito ? `${formatearImporte(k.credito)} al fiado` : 'todo al contado'}>
          <Importe valor={k.ventas} />
        </Stat>
        <Stat compacto etiqueta="Gastos y compras" nota="salidas de caja">
          <Importe valor={k.gastos} />
        </Stat>
        <Stat compacto etiqueta="Ganancia estimada" rol="ganancia" nota="de lo vendido hoy">
          <Importe valor={k.margen} />
        </Stat>
        <Stat compacto etiqueta="Por cobrar" rol="fiado" nota={`${k.clientes} ${k.clientes === 1 ? 'cliente' : 'clientes'} con fiado`}>
          <Importe valor={k.porCobrar} />
        </Stat>
      </div>
      <output className={propios.estadoCopia}>{copia}</output>
    </section>
  )
}
