import { useEntradaVisible } from '../../shared/hooks/useEntradaVisible.js'
import { Icono } from '../../shared/ui/Icono.jsx'
import { Marca } from '../../shared/ui/Marca.jsx'
import { DESCRIPCION_PANEL, INVENTARIO, KPIS } from './datos.js'
import estilos from './Inicio.module.css'
import { Telefono } from './Telefono.jsx'

export function CapturaPanel() {
  const entrada = useEntradaVisible()

  return (
    <div className={estilos.captura} {...entrada}>
      <figure className={estilos.navegadorCaja}>
        <span className={estilos.ejemploSello}>Vista de ejemplo</span>
        <p className="solo-lectores">{DESCRIPCION_PANEL}</p>
        <div className={estilos.navegador} aria-hidden="true">
          <div className={estilos.barra}>
            <span className={estilos.puntos}>
              <span />
              <span />
              <span />
            </span>
            <span className={estilos.url}>gemmype.pe/panel</span>
          </div>

          <div className={estilos.cuerpoPanel}>
            <div className={estilos.lateral}>
              <p className={estilos.lateralMarca}>
                <Marca tamano={20} />
                GemMype
              </p>
              <ul className={estilos.lateralLista}>
                <li data-activo="true">
                  <Icono nombre="tienda" tamano={18} />
                  Mi tienda
                </li>
                <li>
                  <Icono nombre="agentes" tamano={18} />
                  Agentes
                </li>
                <li>
                  <Icono nombre="simulador" tamano={18} />
                  Simulador
                </li>
              </ul>
            </div>

            <div className={estilos.principal}>
              <p className={estilos.panelTitulo}>
                <strong>Bodega Doña Rosa</strong>
                <span>Hoy</span>
              </p>

              <ul className={estilos.kpis}>
                {KPIS.map((k) => (
                  <li key={k.clave} className={estilos.kpi} data-k={k.clave}>
                    <span className={estilos.kpiEtiqueta}>{k.etiqueta}</span>
                    <strong className={estilos.kpiValor}>{k.valor}</strong>
                  </li>
                ))}
              </ul>

              <div className={estilos.panelFilas}>
                <table className={estilos.tabla}>
                  <caption>Inventario</caption>
                  <thead>
                    <tr>
                      <th scope="col">Producto</th>
                      <th scope="col">Stock</th>
                      <th scope="col">Estado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {INVENTARIO.map((fila) => (
                      <tr key={fila.producto}>
                        <td>{fila.producto}</td>
                        <td className={estilos.cifra}>{fila.stock}</td>
                        <td>
                          {fila.bajo ? (
                            <span className={estilos.alerta}>
                              <Icono nombre="aviso" tamano={14} />
                              Stock bajo
                            </span>
                          ) : (
                            <span className={estilos.normal}>
                              <Icono nombre="ok" tamano={14} />
                              Normal
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                <div className={estilos.miniChat}>
                  <p className={estilos.miniChatTitulo}>WhatsApp</p>
                  <p className={`${estilos.burbuja} ${estilos.burbujaDueno}`}>Fié S/ 12 a Rosa</p>
                  <p className={`${estilos.burbuja} ${estilos.burbujaBot}`}>Anotado. Rosa debe S/ 12</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </figure>
      <Telefono />
    </div>
  )
}
