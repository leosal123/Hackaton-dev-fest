import { useState } from 'react'
import { Badge } from '../shared/ui/Badge.jsx'
import { Button } from '../shared/ui/Button.jsx'
import { Card } from '../shared/ui/Card.jsx'
import { Empty } from '../shared/ui/Empty.jsx'
import { Importe } from '../shared/ui/Importe.jsx'
import { Stat } from '../shared/ui/Stat.jsx'
import { Tabs } from '../shared/ui/Tabs.jsx'
import estilos from './Muestra.module.css'

const superficies = ['fondo', 'superficie', 'hundido', 'linea', 'borde', 'marca', 'marca-fondo']
const roles = ['stock', 'fiado', 'ganancia', 'percepcion', 'orquestador', 'validador', 'persistencia']
const escala = ['t-xs', 't-sm', 't-base', 't-lg', 't-xl', 't-2xl', 't-3xl']

const fiados = [
  { cliente: 'María Quispe', monto: 48.5 },
  { cliente: 'Don Teófilo Huamán', monto: 312 },
  { cliente: 'Pensión «La Esquina»', monto: 1284.9 },
]

const pasos = [
  { rol: 'percepcion', estado: 'ok', detalle: 'Audio transcrito · 1840 ms · 950/60 tokens' },
  { rol: 'orquestador', estado: 'ok', detalle: 'Propone venta y fiado · 640 ms · 812/96 tokens' },
  { rol: 'validador', estado: 'ok', detalle: 'Acepta la venta, descarta el fiado · 2 ms' },
  { rol: 'persistencia', estado: 'omitido', detalle: 'Sin operaciones que guardar' },
]

export function Component() {
  const [vista, setVista] = useState('hoy')

  return (
    <div className={estilos.muestra}>
      <h1>Muestra de diseño</h1>

      <section className={estilos.bloque} aria-labelledby="m-numeros">
        <h2 id="m-numeros">Cifras del día</h2>
        <div className={estilos.cifras}>
          <Stat etiqueta="Ventas de hoy" rol="ganancia" nota="23 ventas, 4 al fiado">
            <Importe valor={1284.5} />
          </Stat>
          <Stat etiqueta="Por cobrar" rol="fiado" nota="3 clientes">
            <Importe valor={1645.4} />
          </Stat>
          <Stat etiqueta="Productos con stock bajo" rol="stock" nota="Reponer esta semana">
            7
          </Stat>
        </div>
      </section>

      <section className={estilos.bloque} aria-labelledby="m-tabs">
        <h2 id="m-tabs">Fiados y stock</h2>
        <Tabs
          etiqueta="Vista del panel"
          valor={vista}
          onCambio={setVista}
          opciones={[
            { id: 'hoy', etiqueta: 'Hoy' },
            { id: 'fiados', etiqueta: 'Fiados' },
            { id: 'stock', etiqueta: 'Stock' },
          ]}
        >
          {vista === 'fiados' && (
            <Card as="div" rol="fiado">
              <ul className={estilos.lista}>
                {fiados.map(({ cliente, monto }) => (
                  <li key={cliente}>
                    <span>{cliente}</span>
                    <Importe valor={monto} />
                  </li>
                ))}
              </ul>
            </Card>
          )}
          {vista === 'stock' && (
            <Card as="div" rol="stock">
              <p>Arroz Costeño 5 kg: quedan 3 unidades. Aceite Primor 1 L: quedan 5.</p>
            </Card>
          )}
          {vista === 'hoy' && (
            <Empty titulo="Aún no hay ventas hoy" icono="ganancia">
              <p>Cuando registres una venta por WhatsApp aparecerá aquí.</p>
              <Button>Abrir el simulador</Button>
            </Empty>
          )}
        </Tabs>
      </section>

      <section className={estilos.bloque} aria-labelledby="m-agentes">
        <h2 id="m-agentes">Recorrido de agentes</h2>
        <ol className={estilos.pasos}>
          {pasos.map(({ rol, estado, detalle }) => (
            <li key={rol}>
              <Card as="div" rol={rol}>
                <div className={estilos.paso}>
                  <Badge estado={estado} />
                  <p>{detalle}</p>
                </div>
              </Card>
            </li>
          ))}
        </ol>
      </section>

      <section className={estilos.bloque} aria-labelledby="m-controles">
        <h2 id="m-controles">Controles y estados</h2>
        <div className={estilos.fila}>
          <Button>Registrar abono</Button>
          <Button variante="secundario">Ajustar stock</Button>
          <Button variante="fantasma">Cancelar</Button>
          <Button ocupado>Guardando…</Button>
        </div>
        <div className={estilos.fila}>
          <Badge estado="en_curso" />
          <Badge estado="ok" />
          <Badge estado="error" />
          <Badge estado="omitido" />
          <Badge estado="propuesta" />
          <Badge estado="aceptada" />
          <Badge estado="descartada" />
          <Badge>Sin estado</Badge>
        </div>
      </section>

      <section className={estilos.bloque} aria-labelledby="m-color">
        <h2 id="m-color">Color y tipografía</h2>
        <ul className={estilos.muestras}>
          {superficies.map((nombre) => (
            <li key={nombre}>
              <span className={estilos.color} style={{ background: `var(--${nombre})` }} />
              {nombre}
            </li>
          ))}
          {roles.map((nombre) => (
            <li key={nombre}>
              <span
                className={estilos.color}
                style={{ background: `var(--${nombre}-fondo)`, color: `var(--${nombre}-tinta)` }}
              >
                Aa
              </span>
              {nombre}
            </li>
          ))}
        </ul>
        <div className={estilos.escala}>
          {escala.map((token) => (
            <p key={token} style={{ fontSize: `var(--${token})`, maxWidth: 'none' }}>
              {token}: ñandú, ¿cuánto cuesta? S/ 1,284.50
            </p>
          ))}
        </div>
      </section>
    </div>
  )
}
