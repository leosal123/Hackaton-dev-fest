import { Link, useMatch } from 'react-router'
import css from '../../shared/ui/Pagina.module.css'

function Terminos() {
  return (
    <>
      <section>
        <h2>Qué hace GemMype</h2>
        <p>El piloto ayuda a anotar ventas, compras, gastos, fiados, abonos y ajustes de inventario desde WhatsApp. Los registros del panel sirven para gestionar tu negocio.</p>
      </section>
      <section>
        <h2>Activación y acceso</h2>
        <p>El alta depende de la disponibilidad del piloto. Cuando tengas acceso, escribe «hola» al bot y completa el rubro y el nombre de tu negocio. Luego escribe «panel» para recibir tu enlace personal. Si necesitas renovarlo, escribe «panel nuevo».</p>
      </section>
      <section>
        <h2>Uso del asistente</h2>
        <p>Revisa las operaciones confirmadas y aclara cualquier dato dudoso. Conserva los comprobantes de tu negocio y evita enviar contraseñas, documentos o datos de terceros que no sean necesarios para el registro.</p>
      </section>
    </>
  )
}

function Privacidad() {
  return (
    <>
      <section>
        <h2>Información del registro</h2>
        <p>GemMype usa el número de WhatsApp, el rubro y el nombre del negocio para gestionar el alta. Los mensajes, las notas de voz y las fotos que envíes pueden contener datos de las operaciones que pides registrar.</p>
      </section>
      <section>
        <h2>Cómo se usa</h2>
        <p>WhatsApp es el canal de entrada. Gemini interpreta mensajes para preparar operaciones que el sistema valida antes de guardar. El panel permite consultar los movimientos del negocio mediante un enlace personal.</p>
      </section>
      <section>
        <h2>Consultas sobre tus datos</h2>
        <p>El contacto publicado por el equipo de GemMype es <a className={css.enlaceTactil} href="mailto:sleonardo.contacto@gmail.com">sleonardo.contacto@gmail.com</a>. Para tu primera consulta, explica qué necesitas y evita adjuntar archivos con información innecesaria.</p>
      </section>
    </>
  )
}

export function Component() {
  const privacidad = Boolean(useMatch('/privacidad'))
  const titulo = privacidad ? 'Privacidad' : 'Términos de uso'

  return (
    <article className={css.pagina}>
      <title>{titulo} · GemMype</title>
      <header>
        <h1>{titulo}</h1>
        <p className={css.subtitulo}>Borrador informativo del piloto, sujeto a validación antes de su publicación.</p>
      </header>
      {privacidad ? <Privacidad /> : <Terminos />}
      <Link className={css.enlaceBloque} to={privacidad ? '/terminos' : '/privacidad'}>{privacidad ? 'Ver términos de uso' : 'Ver privacidad'}</Link>
    </article>
  )
}
