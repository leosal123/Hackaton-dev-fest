import { useRef, useState } from 'react'
import { nuevaClaveIdempotencia, useComando } from '../../shared/api/consultas.js'
import { formatearImporte } from '../../shared/format/moneda.js'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Button } from '../../shared/ui/Button.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import { Dialogo } from '../../shared/ui/Dialogo.jsx'
import estilos from '../../shared/ui/Pagina.module.css'

export function Fiados({ panel, tienda, soloLectura = false }) {
  const [cliente, setCliente] = useState(null)
  const enviado = useRef(false)
  const comando = useComando(tienda)
  const deudas = Object.entries(panel.fiados).sort(([, a], [, b]) => b - a)

  return (
    <Card rol="fiado" aria-labelledby="titulo-fiados">
      <h2 id="titulo-fiados">Fiados</h2>
      {comando.isError && (
        <Aviso tono="stock" icono="error" role="alert">
          {comando.error.message}
        </Aviso>
      )}
      {deudas.length === 0 ? (
        <p className={estilos.suave}>Nadie te debe por ahora.</p>
      ) : (
        <div className={estilos.desplazable}>
          <table className={estilos.tabla}>
            <thead>
              <tr>
                <th scope="col">Cliente</th>
                <th scope="col" className={estilos.num}>Debe</th>
                {!soloLectura && <th scope="col"><span className="solo-lectores">Acciones</span></th>}
              </tr>
            </thead>
            <tbody>
              {deudas.map(([nombre, saldo]) => (
                <tr key={nombre}>
                  <th scope="row">{nombre}</th>
                  <td className={estilos.num}>{formatearImporte(saldo)}</td>
                  {!soloLectura && (
                    <td>
                      <Button variante="fantasma" onClick={() => setCliente({ nombre, saldo })} aria-label={`Registrar abono de ${nombre}`}>
                        Abono
                      </Button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Dialogo abierto={Boolean(cliente)} titulo={cliente ? `Abono de ${cliente.nombre}` : ''} onCerrar={() => setCliente(null)}>
        {cliente && (
          <FormAbono
            cliente={cliente}
            onCancelar={() => setCliente(null)}
            onGuardar={(monto) => {
              if (enviado.current) return
              enviado.current = true
              comando.mutate(
                { tipo: 'registrar_abono', datos: { cliente: cliente.nombre, monto }, idempotency_key: nuevaClaveIdempotencia() },
                { onSettled: () => { enviado.current = false } },
              )
              setCliente(null)
            }}
          />
        )}
      </Dialogo>
    </Card>
  )
}

function FormAbono({ cliente, onGuardar, onCancelar }) {
  const [valor, setValor] = useState('')
  const monto = Math.round(Number(valor.replace(',', '.')) * 100) / 100
  const valido = valor !== '' && Number.isFinite(monto) && monto > 0 && monto <= cliente.saldo
  return (
    <form
      className={estilos.lista}
      onSubmit={(e) => {
        e.preventDefault()
        if (valido) onGuardar(monto)
      }}
    >
      <p>Debe {formatearImporte(cliente.saldo)}.</p>
      <label className={estilos.campo}>
        Monto que pagó (S/)
        <input type="text" inputMode="decimal" pattern="[0-9]+([.,][0-9]{1,2})?" required value={valor} onChange={(e) => setValor(e.target.value)} />
      </label>
      <div className={estilos.fila}>
        <Button type="submit" disabled={!valido}>Registrar abono</Button>
        <Button variante="secundario" onClick={onCancelar}>Cancelar</Button>
      </div>
    </form>
  )
}
