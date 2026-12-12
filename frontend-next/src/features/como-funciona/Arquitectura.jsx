import { useEntradaVisible } from '../../shared/hooks/useEntradaVisible.js'
import { Icono } from '../../shared/ui/Icono.jsx'
import { MODULOS } from './contenido.js'
import estilos from './Arquitectura.module.css'

const DESCRIPCION =
  'Diagrama de arquitectura. El dueño escribe por WhatsApp y Meta Cloud API envía el mensaje a Cloud Run con FastAPI. Cloud Run usa Gemini para entender y decidir, y Firestore para guardar. El panel web muestra los datos de la tienda a través del backend.'

export function Arquitectura() {
  const entrada = useEntradaVisible()

  return (
    <figure className={estilos.diagrama} {...entrada}>
      <ol className={estilos.flujo} aria-label={DESCRIPCION}>
        <li className={estilos.nodo} data-tono="ganancia">
          <h3>
            <Icono nombre="simulador" tamano={20} /> WhatsApp / Meta Cloud API
          </h3>
          <p>El dueño escribe al número de WhatsApp Business. Meta envía el webhook POST /webhook/whatsapp.</p>
        </li>
        <li className={estilos.nodo} data-tono="neutro">
          <h3>
            <Icono nombre="agentes" tamano={20} /> Cloud Run (FastAPI)
          </h3>
          <p>Backend en Python, un monolito modular con estos módulos:</p>
          <ul className={estilos.modulos} aria-label="Módulos del backend">
            {MODULOS.map((modulo) => (
              <li key={modulo}>
                <code>{modulo}</code>
              </li>
            ))}
          </ul>
        </li>
        <li className={estilos.nodo} data-grupo="">
          <ul className={estilos.subnodos} aria-label="Servicios que usa el backend">
            <li className={estilos.subnodo} data-tono="orquestador">
              <h3>
                <Icono nombre="chispa" tamano={20} /> Gemini
              </h3>
              <p>Percepción (audio y fotos) y Orquestador con Function Calling.</p>
            </li>
            <li className={estilos.subnodo} data-tono="persistencia">
              <h3>
                <Icono nombre="archivo" tamano={20} /> Firestore
              </h3>
              <p>Un documento por tienda, con escritura en transacción.</p>
            </li>
          </ul>
        </li>
        <li className={estilos.nodo} data-tono="ganancia">
          <h3>
            <Icono nombre="panel" tamano={20} /> Panel web
          </h3>
          <p>El dueño lo abre con su enlace personal. Se actualiza en vivo: consulta cada 2,5 segundos.</p>
        </li>
      </ol>
      <figcaption className={estilos.leyenda}>
        Los secretos (firma de Meta, claves) los guarda Secret Manager. Cada flecha va de un servicio al siguiente en el
        mismo orden de la lista.
      </figcaption>
    </figure>
  )
}
