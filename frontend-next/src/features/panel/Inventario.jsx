import { useRef, useState } from 'react'
import { nuevaClaveIdempotencia, useComando } from '../../shared/api/consultas.js'
import { formatearImporte } from '../../shared/format/moneda.js'
import { stockBajo } from '../../shared/negocio/kpis.js'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Barra } from '../../shared/ui/Barra.jsx'
import { Button } from '../../shared/ui/Button.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import { Dialogo } from '../../shared/ui/Dialogo.jsx'
import estilos from '../../shared/ui/Pagina.module.css'
import propios from './Panel.module.css'

export function Inventario({ panel, tienda, soloLectura = false }) {
  const [editando, setEditando] = useState(null)
  const enviado = useRef(false)
  const comando = useComando(tienda)
  const productos = Object.entries(panel.inventario).sort(([, a], [, b]) => Number(stockBajo(b)) - Number(stockBajo(a)) || a.nombre.localeCompare(b.nombre))
  const tope = Math.max(1, ...productos.map(([, p]) => Math.max(p.stock, (p.minimo || 0) * 2)))

  return (
    <Card aria-labelledby="titulo-inventario">
      <h2 id="titulo-inventario">Inventario</h2>
      {comando.isError && (
        <Aviso tono="stock" icono="error" role="alert">
          {comando.error.message}
        </Aviso>
      )}
      {productos.length === 0 ? (
        <p className={estilos.suave}>Sin productos todavía.</p>
      ) : (
        <div className={estilos.desplazable}>
          <table className={estilos.tabla}>
            <thead>
              <tr>
                <th scope="col">Producto</th>
                <th scope="col">Stock</th>
                <th scope="col" className={estilos.num}>Precio</th>
                {!soloLectura && <th scope="col"><span className="solo-lectores">Acciones</span></th>}
              </tr>
            </thead>
            <tbody>
              {productos.map(([clave, p]) => (
                <tr key={clave}>
                  <th scope="row">
                    {p.nombre}
                    <div className={estilos.suave}>{p.unidad}</div>
                  </th>
                  <td>
                    <div className={propios.stockCelda}>
                      <span className={propios.cifra}>{p.stock}</span>
                      <Barra valor={p.stock / tope} tono={stockBajo(p) ? 'stock' : 'ganancia'} />
                      {stockBajo(p) && <Badge rol="stock">Bajo</Badge>}
                    </div>
                  </td>
                  <td className={estilos.num}>{formatearImporte(p.precio)}</td>
                  {!soloLectura && (
                    <td>
                      <Button variante="fantasma" onClick={() => setEditando({ clave, ...p })} aria-label={`Ajustar stock de ${p.nombre}`}>
                        Ajustar
                      </Button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Dialogo abierto={Boolean(editando)} titulo={editando ? `Ajustar stock: ${editando.nombre}` : ''} onCerrar={() => setEditando(null)}>
        {editando && (
          <FormStock
            producto={editando}
            onCancelar={() => setEditando(null)}
            onGuardar={(stock) => {
              if (enviado.current) return
              enviado.current = true
              comando.mutate(
                { tipo: 'ajustar_stock', datos: { producto: editando.clave, stock }, idempotency_key: nuevaClaveIdempotencia() },
                { onSettled: () => { enviado.current = false } },
              )
              setEditando(null)
            }}
          />
        )}
      </Dialogo>
    </Card>
  )
}

function FormStock({ producto, onGuardar, onCancelar }) {
  const [valor, setValor] = useState(String(producto.stock))
  const numero = Number(valor)
  const valido = valor !== '' && Number.isInteger(numero) && numero >= 0 && numero <= 10_000
  return (
    <form
      className={estilos.lista}
      onSubmit={(e) => {
        e.preventDefault()
        if (valido) onGuardar(numero)
      }}
    >
      <label className={estilos.campo}>
        Unidades en stock ({producto.unidad})
        <input type="number" inputMode="numeric" min="0" max="10000" step="1" required value={valor} onChange={(e) => setValor(e.target.value)} />
      </label>
      <div className={estilos.fila}>
        <Button type="submit" disabled={!valido}>Guardar</Button>
        <Button variante="secundario" onClick={onCancelar}>Cancelar</Button>
      </div>
    </form>
  )
}
