import { useState } from 'react'
import { Gema } from '../../shared/ui/Gema.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { Marca } from '../../shared/ui/Marca.jsx'
import { Tabs } from '../../shared/ui/Tabs.jsx'
import { ONDA } from './datos.js'
import vista from './PortadaViva.module.css'

const casos = [
  {
    id: 'fiado', etiqueta: 'Fiados', icono: 'fiado',
    apuntes: [['Rosa se llevó arroz y aceite', 'S/ 12,00'], ['Volvió y dejó un abono', 'S/ 5,00']],
    titulo: 'Saldo de Rosa', importe: 'S/ 7,00', destino: 'Por cobrar',
  },
  {
    id: 'stock', etiqueta: 'Stock', icono: 'stock',
    apuntes: [['Gaseosas al abrir', '8 unidades'], ['Gaseosas vendidas', '6 unidades']],
    titulo: 'Quedan en el estante', importe: '2 unidades', destino: 'Inventario',
  },
  {
    id: 'caja', etiqueta: 'Caja', icono: 'ganancia',
    apuntes: [['Entró por ventas al contado', 'S/ 95,00'], ['Salió por gastos pagados', 'S/ 18,00']],
    titulo: 'Saldo de esos movimientos', importe: 'S/ 77,00', destino: 'Resumen del día',
  },
]

export function RegistroPortada() {
  return (
    <figure className={vista.tablero}>
      <Gema className={vista.gemaFondo} />
      <figcaption className={vista.tableroTitulo}>
        <Marca tamano={31} />
        <span><strong>GemMype</strong><small>Conversación de ejemplo</small></span>
      </figcaption>
      <div className={vista.mensajeVoz}>
        <Icono nombre="microfono" tamano={20} />
        <svg className={vista.onda} viewBox="0 0 100 24" aria-hidden="true">
          {ONDA.map((altura, i) => <rect key={i} x={i * 4.1} y={(24 - altura) / 2} width="2.6" height={altura} rx="1.3" />)}
        </svg>
        <span aria-hidden="true">0:07</span>
      </div>
      <p className={vista.transcripcion}>«Vendí dos gaseosas y un pan. Nueve soles al contado.»</p>
      <div className={vista.ticket}>
        <p><span className={vista.check}><Icono nombre="ok" tamano={17} /></span> Venta registrada</p>
        <div><span>2 gaseosas y 1 pan</span><strong>S/ 9,00</strong></div>
        <small>Al contado</small>
      </div>
    </figure>
  )
}

export function CuadernoDemo() {
  const [activo, cambiar] = useState(casos[0].id)
  const caso = casos.find(({ id }) => id === activo)

  return (
    <aside className={vista.comparacion} aria-labelledby="titulo-comparacion">
      <h3 id="titulo-comparacion">Del cuaderno al panel</h3>
      <Tabs etiqueta="Qué quieres revisar" valor={activo} onCambio={cambiar} opciones={casos}>
        <div className={vista.doble} key={caso.id}>
          <div className={vista.hoja}>
            <p className={vista.rotulo}><Icono nombre="fiado" tamano={17} /> En el cuaderno</p>
            <dl>
              {caso.apuntes.map(([concepto, monto]) => (
                <div key={concepto}><dt>{concepto}</dt><dd>{monto}</dd></div>
              ))}
            </dl>
          </div>
          <div className={vista.ficha}>
            <p className={vista.rotulo}><Icono nombre={caso.icono} tamano={17} /> {caso.destino}</p>
            <div className={vista.resultado}>
              <span>{caso.titulo}</span>
              <strong>{caso.importe}</strong>
            </div>
          </div>
        </div>
      </Tabs>
      <p className={vista.ejemploNota}>Ejemplo con datos ficticios.</p>
    </aside>
  )
}
