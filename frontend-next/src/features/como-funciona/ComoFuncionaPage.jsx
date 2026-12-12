import { Link } from 'react-router'
import { Button } from '../../shared/ui/Button.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'
import { Arquitectura } from './Arquitectura.jsx'
import { COMANDOS, REGISTRO, SEGURIDAD, VERIFICACION_WEBHOOK } from './contenido.js'
import { Demo } from './Demo.jsx'
import estilos from './ComoFunciona.module.css'

export function Component() {
  return (
    <div className={estilos.pagina}>
      <header className={estilos.encabezado}>
        <h1>Cómo funciona GemMype</h1>
        <p className={estilos.bajada}>
          Escribes por WhatsApp como siempre. Por dentro, cuatro agentes leen tu mensaje, lo revisan y lo anotan en tu
          tienda. Aquí ves cada paso.
        </p>
      </header>

      <section className={estilos.seccion} aria-labelledby="titulo-demo">
        <h2 id="titulo-demo">Un mensaje, paso a paso</h2>
        <p className={estilos.intro}>
          Elige un escenario y recorre el camino que sigue el mensaje, desde el teléfono del dueño hasta el panel.
        </p>
        <Demo />
      </section>

      <section className={estilos.seccion} aria-labelledby="titulo-arquitectura">
        <h2 id="titulo-arquitectura">La arquitectura</h2>
        <Arquitectura />
      </section>

      <section className={estilos.seccion} aria-labelledby="titulo-whatsapp">
        <h2 id="titulo-whatsapp">La conexión con WhatsApp</h2>
        <div className={estilos.rejilla}>
          <Card as="div">
            <h3>Registro</h3>
            <ol className={estilos.pasos}>
              {REGISTRO.map((paso) => (
                <li key={paso.titulo}>
                  <strong>{paso.titulo}.</strong> {paso.texto}
                </li>
              ))}
            </ol>
          </Card>
          <Card as="div">
            <h3>Comandos</h3>
            <dl className={estilos.comandos}>
              {COMANDOS.map(({ comando, texto }) => (
                <div key={comando}>
                  <dt>
                    <code>{comando}</code>
                  </dt>
                  <dd>{texto}</dd>
                </div>
              ))}
            </dl>
          </Card>
          <Card as="div">
            <h3>Cómo se verifica el webhook</h3>
            <ul className={estilos.verificaciones}>
              {VERIFICACION_WEBHOOK.map((texto) => (
                <li key={texto}>
                  <Icono nombre="ok" tamano={18} />
                  <span>{texto}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </section>

      <section className={estilos.seccion} aria-labelledby="titulo-seguridad">
        <h2 id="titulo-seguridad">Seguridad y privacidad</h2>
        <ul className={estilos.seguridad}>
          {SEGURIDAD.map(({ titulo, texto, rol }) => (
            <li key={titulo} data-con-rol={rol ? '' : undefined}>
              <Card as="article" rol={rol}>
                <h3>{titulo}</h3>
                <p>{texto}</p>
              </Card>
            </li>
          ))}
        </ul>
      </section>

      <section className={estilos.cta} aria-labelledby="titulo-cta">
        <h2 id="titulo-cta">Míralo funcionar con tus palabras</h2>
        <p>Escribe tu propio mensaje en el simulador o recorre las tiendas de ejemplo. No necesitas registrarte.</p>
        <div className={estilos.botones}>
          <Button as={Link} to="/simulador" variante="primario">
            Probar con mi propio mensaje
          </Button>
          <Button as={Link} to="/entrar" variante="secundario">
            Ver tiendas de ejemplo
          </Button>
        </div>
      </section>
    </div>
  )
}
