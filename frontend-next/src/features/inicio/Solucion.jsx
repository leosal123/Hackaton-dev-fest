import { useEntradaVisible } from '../../shared/hooks/useEntradaVisible.js'
import { Icono } from '../../shared/ui/Icono.jsx'
import { IconoWhatsApp } from './BotonRegistro.jsx'
import { ConCursiva } from './Cursiva.jsx'
import { AGENTES, SOLUCION } from './datos.js'
import estilos from './Inicio.module.css'

const NODOS = [
  { x: 86, y: 50 },
  { x: 314, y: 50 },
  { x: 86, y: 290 },
  { x: 314, y: 290 },
]

function Diagrama() {
  const entrada = useEntradaVisible()

  return (
    <figure className={estilos.diagrama} {...entrada}>
      <svg viewBox="0 0 400 340" role="img" aria-labelledby="diagrama-titulo diagrama-desc" focusable="false">
        <title id="diagrama-titulo">Cómo trabaja GemMype</title>
        <desc id="diagrama-desc">
          Tu WhatsApp está en el centro y se conecta con cuatro agentes, en este orden: Percepción, Orquestador, Validador y
          Persistencia.
        </desc>
        {NODOS.map((n, indice) => (
          <line key={n.x + '-' + n.y} className={estilos.hilo} pathLength={1} data-paso={indice + 1} x1="200" y1="170" x2={n.x} y2={n.y} />
        ))}
        <polygon className={estilos.hexagono} points="200,104 257,137 257,203 200,236 143,203 143,137" />
        <g className={estilos.hexagonoIcono} transform="translate(174 144) scale(2.17)">
          <path d="M12.04 2a9.9 9.9 0 0 0-8.5 14.9L2 22l5.25-1.38A9.9 9.9 0 1 0 12.04 2zm0 1.8a8.1 8.1 0 1 1-4.3 15l-.3-.18-3.1.8.83-3.03-.2-.32A8.1 8.1 0 0 1 12.04 3.8z" />
          <path d="M8.6 7.5c-.2 0-.5.1-.7.4-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3.1 4.9 4.3 2.4.9 2.9.7 3.4.7.5-.1 1.7-.7 1.9-1.4.2-.7.2-1.2.2-1.4-.1-.1-.3-.2-.6-.4l-1.9-.9c-.3-.1-.5-.1-.7.1-.2.3-.8 1-.9 1.2-.2.2-.3.2-.6.1-.3-.2-1.2-.4-2.3-1.4-.9-.8-1.4-1.7-1.6-2-.2-.3 0-.4.1-.6l.4-.5c.1-.2.2-.3.3-.5.1-.2 0-.4 0-.5l-.9-2.1c-.2-.5-.5-.5-.7-.5z" />
        </g>
        {AGENTES.map((a, i) => (
          <g key={a.nombre} className={estilos.etapaDiagrama} data-paso={i + 1}>
            <rect className={estilos.nodo} x={NODOS[i].x - 80} y={NODOS[i].y - 22} width="160" height="44" rx="22" />
            <circle className={estilos.nodoNumero} cx={NODOS[i].x - 56} cy={NODOS[i].y} r="13" />
            <text className={estilos.nodoCifra} x={NODOS[i].x - 56} y={NODOS[i].y + 5} textAnchor="middle">
              {i + 1}
            </text>
            <text className={estilos.nodoTexto} x={NODOS[i].x - 38} y={NODOS[i].y + 6}>
              {a.nombre}
            </text>
          </g>
        ))}
      </svg>
      <figcaption className={estilos.diagramaPie}>
        <IconoWhatsApp tamano={18} /> Tu WhatsApp, en el centro
      </figcaption>
    </figure>
  )
}

export function Solucion() {
  return (
    <section
      id="solucion"
      aria-labelledby="titulo-solucion"
      className={`${estilos.banda} ${estilos.bandaMenta}`}
    >
      <div className={`${estilos.interior}`}>
        <div className={estilos.encabezado}>
          <h2 id="titulo-solucion" className={estilos.titulo2}>
            <ConCursiva texto="GemMype convierte tu WhatsApp en *tu mejor ayudante*" />
          </h2>
        </div>
        <div className={estilos.solucionCuerpo}>
          <ul className={estilos.puntos6}>
            {SOLUCION.map((p) => (
              <li key={p.titulo}>
                <span className={estilos.puntoIcono}>
                  <Icono nombre={p.icono} tamano={22} />
                </span>
                <div>
                  <strong>{p.titulo}</strong>
                  <p>{p.texto}</p>
                </div>
              </li>
            ))}
          </ul>
          <Diagrama />
        </div>
      </div>
    </section>
  )
}
