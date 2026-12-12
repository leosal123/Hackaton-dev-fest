import { useEffect, useRef } from 'react'
import { Link } from 'react-router'
import { Button } from '../../shared/ui/Button.jsx'
import { Gema } from '../../shared/ui/Gema.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { BotonRegistro } from './BotonRegistro.jsx'
import { CapturaPanel } from './CapturaPanel.jsx'
import { ConCursiva } from './Cursiva.jsx'
import { DIA, INCLUYE_PILOTO, PROBLEMAS, RUBROS } from './datos.js'
import { Funciones } from './Funciones.jsx'
import estilos from './Inicio.module.css'
import { Solucion } from './Solucion.jsx'
import { CuadernoDemo, RegistroPortada } from './PortadaViva.jsx'
import viva from './PortadaViva.module.css'

function Heroe() {
  return (
    <section className={`${estilos.heroe} ${viva.heroBase}`} aria-labelledby="titulo-inicio">
      <div className={`${estilos.interior} ${viva.columnas}`}>
        <div className={viva.relato}>
          <h1 id="titulo-inicio" className={viva.titulo}>
            <span>Tú atiendes.</span>{' '}
            <span className={viva.marcado}>Yo anoto.</span>
          </h1>
          <p className={viva.bajada}>
            Mándame un audio, una foto o un mensaje por WhatsApp y llevo tus ventas, fiados y stock como un ayudante de mostrador.
          </p>
          <div className={viva.acciones}>
            <BotonRegistro />
            <Button as={Link} to="/como-funciona" variante="secundario" tamano="grande">
              Ver cómo funciona
              <Icono nombre="flecha" tamano={20} />
            </Button>
          </div>
          <p className={viva.nota}>Para las mypes del Perú. Con el WhatsApp de siempre.</p>
          <Link className={viva.probar} to="/simulador">Probar sin registrarme</Link>
        </div>
        <RegistroPortada />
      </div>
    </section>
  )
}

function Problema() {
  return (
    <section aria-labelledby="titulo-dolor" className={`${estilos.banda} ${estilos.bandaCrema} ${viva.casosSeccion}`}>
      <div className={`${estilos.interior} ${viva.problemaColumnas}`}>
        <div className={viva.problemaTexto}>
          <div className={estilos.encabezadoIzq}>
            <h2 id="titulo-dolor" className={estilos.titulo2}>
              <ConCursiva texto="Cuando el cuaderno *ya no alcanza*" />
            </h2>
            <p className={estilos.lead}>
              Un fiado que queda en otra página o un conteo que se olvida pesan cuando toca cerrar la caja.
            </p>
          </div>
          <ul className={estilos.problemas}>
            {PROBLEMAS.map(({ titulo, texto, icono }) => (
              <li key={titulo} className={estilos.problema}>
                <span className={estilos.problemaIcono}><Icono nombre={icono} tamano={22} /></span>
                <div><h3>{titulo}</h3><p>{texto}</p></div>
              </li>
            ))}
          </ul>
        </div>
        <CuadernoDemo />
      </div>
    </section>
  )
}

function Rubros() {
  return (
    <section aria-labelledby="titulo-rubros" className={estilos.seccion}>
      <div className={estilos.interior}>
        <div className={estilos.encabezado}>
          <h2 id="titulo-rubros" className={estilos.titulo2}>
            <ConCursiva texto="Hecho para negocios *como el tuyo*" />
          </h2>
          <p className={estilos.lead}>
            Hables como hables en tu mostrador, GemMype te entiende. Estas son frases de ejemplo de cada rubro.
          </p>
        </div>
        <ul className={estilos.rubros}>
          {RUBROS.map((r) => (
            <li key={r.nombre} className={estilos.rubro}>
              <h3 className={estilos.rubroPestana}>
                <Icono nombre={r.icono} tamano={16} />
                {r.nombre}
              </h3>
              <p className={estilos.frase}>{r.frase}</p>
              <p>{r.texto}</p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}

function UnDia() {
  return (
    <section aria-labelledby="titulo-dia" className={`${estilos.banda} ${estilos.bandaCrema}`}>
      <div className={estilos.interior}>
        <div className={estilos.encabezado}>
          <h2 id="titulo-dia" className={estilos.titulo2}>
            <ConCursiva texto="Un día *con GemMype*" />
          </h2>
          <p className={estilos.lead}>De la cortina que subes en la mañana al resumen con el que cierras la caja.</p>
        </div>
        <ol className={estilos.dia}>
          {DIA.map((d) => (
            <li key={d.titulo} className={estilos.momento}>
              <span className={estilos.momentoIcono}>
                <Icono nombre={d.icono} tamano={24} />
              </span>
              <div className={estilos.momentoCuerpo}>
                <p className={estilos.hora}>{d.hora}</p>
                <h3>{d.titulo}</h3>
                <p>{d.texto}</p>
                {d.resumen ? (
                  <div className={estilos.resumen}>
                    <span className={estilos.resumenSello}>Monto de ejemplo</span>
                    <p className={estilos.resumenTexto}>
                      Hoy vendiste <strong>S/ 185.00</strong> y ganaste <strong>S/ 62.00</strong>.
                    </p>
                  </div>
                ) : null}
              </div>
            </li>
          ))}
        </ol>
        <p className={estilos.aviso}>
          Los montos y los nombres de este día son un ejemplo para que veas cómo se siente. No son cifras reales de ningún
          negocio.
        </p>
      </div>
    </section>
  )
}

function Planes() {
  return (
    <section aria-labelledby="titulo-planes" className={estilos.seccion}>
      <div className={estilos.interior}>
        <div className={estilos.encabezado}>
          <h2 id="titulo-planes" className={estilos.titulo2}>
            <ConCursiva texto="Simple y *transparente*" />
          </h2>
          <p className={estilos.lead}>Sin letra chica: hoy empiezas gratis y, cuando haya plan de pago, te enteras primero.</p>
        </div>
        <div className={estilos.planes}>
          <article className={`${estilos.plan} ${estilos.planPiloto}`} aria-labelledby="plan-piloto">
            <h3 id="plan-piloto">Piloto</h3>
            <p className={estilos.precio}>Gratis</p>
            <p className={estilos.planNota}>mientras dure el piloto</p>
            <ul className={estilos.incluye}>
              {INCLUYE_PILOTO.map((linea) => (
                <li key={linea}>
                  <Icono nombre="ok" tamano={18} />
                  <span>{linea}</span>
                </li>
              ))}
            </ul>
            <div className={estilos.planAccion}>
              <BotonRegistro />
            </div>
          </article>
          <article className={`${estilos.plan} ${estilos.planProximo}`} aria-labelledby="plan-mype">
            <h3 id="plan-mype">Plan Mype</h3>
            <p className={estilos.precio}>Muy pronto</p>
            <p className={estilos.planNota}>Te avisamos por WhatsApp cuando esté listo</p>
          </article>
        </div>
      </div>
    </section>
  )
}

function Cierre() {
  return (
    <section className={estilos.cta} aria-labelledby="titulo-cta">
      <Gema className={estilos.ctaGema} />
      <div className={`${estilos.interior} ${estilos.ctaCuerpo}`}>
        <h2 id="titulo-cta" className={estilos.titulo2}>
          <ConCursiva texto="Empieza hoy, *sin instalar nada*" />
        </h2>
        <p className={estilos.lead}>
          Escríbele «hola» a GemMype. Te pregunta el rubro y el nombre de tu negocio, y desde ese momento anota por ti.
        </p>
        <div className={estilos.acciones}>
          <BotonRegistro variante="sobreAcento" />
        </div>
        <p className={estilos.nota}>Es gratis para empezar. Funciona con el WhatsApp de siempre.</p>
      </div>
    </section>
  )
}

export function Component() {
  const raiz = useRef(null)

  useEffect(() => {
    const elemento = raiz.current
    if (!elemento || typeof IntersectionObserver === 'undefined') return
    const preferencia = window.matchMedia('(prefers-reduced-motion: reduce)')
    const observador = new IntersectionObserver((entradas) => {
      for (const entrada of entradas) {
        if (!entrada.isIntersecting) continue
        observador.unobserve(entrada.target)
        if (preferencia.matches) continue
        entrada.target.animate(
          [{ opacity: 0.86, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }],
          { duration: 420, easing: 'cubic-bezier(.2,.7,.3,1)' },
        )
      }
    }, { threshold: 0.12 })
    for (const hijo of [...elemento.children].slice(1)) observador.observe(hijo)
    return () => observador.disconnect()
  }, [])

  return (
    <div className={estilos.inicio} ref={raiz}>
      <Heroe />
      <CapturaPanel />
      <Funciones />
      <Problema />
      <Solucion />
      <Rubros />
      <UnDia />
      <Planes />
      <Cierre />
    </div>
  )
}
