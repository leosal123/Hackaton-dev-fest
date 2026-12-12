import { Link, Navigate } from 'react-router'
import { useTiendas } from '../../shared/api/consultas.js'
import { hace } from '../../shared/format/fecha.js'
import { useSesion } from '../../shared/sesion/SesionContext.jsx'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Badge } from '../../shared/ui/Badge.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import { Empty } from '../../shared/ui/Empty.jsx'
import { Importe } from '../../shared/ui/Importe.jsx'
import { Stat } from '../../shared/ui/Stat.jsx'
import estilos from '../../shared/ui/Pagina.module.css'
import propios from './Tiendas.module.css'

export function Component() {
  const { tipo } = useSesion()
  if (!tipo) return <Navigate to="/entrar" replace />
  if (tipo === 'dueno') return <Navigate to="/panel" replace />
  return <Tiendas />
}

function Tiendas() {
  const { data, isPending, isError, error } = useTiendas()
  if (isPending) return <output>Cargando tiendas…</output>
  if (!data) return <Aviso tono="stock" icono="error" role="alert">{error?.message}</Aviso>

  const { tiendas, totales, config } = data
  return (
    <div className={estilos.pagina}>
      <header>
        <h1>Tiendas</h1>
        <p className={estilos.subtitulo}>
          Registro {config.registro_abierto ? 'abierto' : 'cerrado'} · hasta {config.max_tiendas} tiendas · {config.cuota_dia} mensajes al día por tienda
        </p>
      </header>
      {isError && <Aviso tono="stock">Sin conexión: mostrando los últimos datos.</Aviso>}
      <div className={propios.totales}>
        <Stat etiqueta="Tiendas" nota={`${totales.simuladas} de ejemplo`}>{totales.tiendas}</Stat>
        <Stat etiqueta="Ventas de hoy" rol="ganancia" nota={totales.ventas_hoy_parciales ? 'Total parcial' : undefined}>
          <Importe valor={totales.ventas_hoy} />
        </Stat>
        <Stat etiqueta="Movimientos">{totales.movimientos}</Stat>
      </div>
      {tiendas.length === 0 ? (
        <Empty icono="tienda" titulo="Todavía no hay tiendas">
          <p>Cuando alguien se registre por WhatsApp, aparecerá aquí.</p>
        </Empty>
      ) : (
        <ul className={propios.fichas}>
          {tiendas.map((t) => (
            <li key={t.id}>
              <Card as="article" aria-labelledby={`tienda-${t.id}`}>
                <div className={estilos.encabezado}>
                  <h2 id={`tienda-${t.id}`} className={propios.nombre}>
                    <Link to={`/panel?tienda=${encodeURIComponent(t.id)}`} className={propios.enlace}>
                      {t.nombre || 'Sin nombre aún'}
                    </Link>
                  </h2>
                  {t.simulada && <Badge estado="propuesta">Ejemplo</Badge>}
                </div>
                <p className={estilos.suave}>
                  {t.rubro_nombre || t.rubro || 'Rubro por definir'} · {t.movimientos} {t.movimientos === 1 ? 'movimiento' : 'movimientos'} · {hace(t.ultima)}
                  {t.etapa !== 'listo' && ' · registrándose'}
                </p>
                <dl className={propios.datos}>
                  <div><dt>Ventas hoy</dt><dd><Importe valor={t.kpis.ventas} /></dd></div>
                  <div><dt>Ganancia</dt><dd><Importe valor={t.kpis.margen} /></dd></div>
                  <div><dt>Por cobrar</dt><dd><Importe valor={t.kpis.por_cobrar} /></dd></div>
                  <div><dt>Productos</dt><dd>{t.productos}</dd></div>
                </dl>
                {t.kpis.parcial && <Badge estado="propuesta">Totales de hoy parciales</Badge>}
                {t.stock_bajo > 0 && <Badge rol="stock">{t.stock_bajo} con stock bajo</Badge>}
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
