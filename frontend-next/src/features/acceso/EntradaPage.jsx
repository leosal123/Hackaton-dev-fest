import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'
import { ErrorApi } from '../../shared/api/cliente.js'
import { obtenerTiendas } from '../../shared/api/endpoints.js'
import { enlaceRegistroWhatsApp, numeroWhatsAppVisible } from '../../shared/negocio/registroWhatsApp.js'
import { cabecerasDe } from '../../shared/sesion/almacen.js'
import { useSesion } from '../../shared/sesion/SesionContext.jsx'
import { Aviso } from '../../shared/ui/Aviso.jsx'
import { Button } from '../../shared/ui/Button.jsx'
import { Card } from '../../shared/ui/Card.jsx'
import estilos from '../../shared/ui/Pagina.module.css'

export function Component() {
  const { tipo, entrar } = useSesion()
  const navegar = useNavigate()
  const [codigo, setCodigo] = useState('')
  const [error, setError] = useState('')
  const [ocupado, setOcupado] = useState(false)

  if (tipo === 'equipo') return <Navigate to="/tiendas" replace />
  if (tipo === 'dueno') return <Navigate to="/panel" replace />

  const enviar = async (evento) => {
    evento.preventDefault()
    const valor = codigo.trim()
    if (!valor) return
    setOcupado(true)
    setError('')
    try {
      const sesion = { tipo: 'k', valor }
      await obtenerTiendas(cabecerasDe(sesion))
      entrar(sesion)
      navegar('/tiendas', { replace: true })
    } catch (e) {
      setError(e instanceof ErrorApi && e.status === 401 ? 'Código incorrecto.' : e.message)
    } finally {
      setOcupado(false)
    }
  }

  return (
    <div className={estilos.pagina}>
      <header>
        <h1>Entrar a GemMype</h1>
        <p className={estilos.subtitulo}>Elige cómo quieres entrar.</p>
      </header>
      <div className={estilos.rejilla}>
        <Card aria-labelledby="titulo-duenos">
          <h2 id="titulo-duenos">Activa el panel de tu negocio</h2>
          <ol className={estilos.lista}>
            <li>
              Escribe <strong>hola</strong> al bot de GemMype por WhatsApp
              {enlaceRegistroWhatsApp && (
                <>{' al '}<a className={estilos.enlaceTactil} href={enlaceRegistroWhatsApp} target="_blank" rel="noopener noreferrer">{numeroWhatsAppVisible}</a></>
              )}.
            </li>
            <li>Elige tu rubro y escribe el nombre de tu negocio cuando te lo pida.</li>
            <li>Envía <strong>panel</strong> y abre el enlace personal que recibas por WhatsApp.</li>
          </ol>
          {enlaceRegistroWhatsApp && (
            <Button as="a" href={enlaceRegistroWhatsApp} target="_blank" rel="noopener noreferrer">
              Empezar por WhatsApp
            </Button>
          )}
          <p className={estilos.suave}>¿Ya recibiste tu enlace? Ábrelo desde el chat. Es personal y vence en 7 días. Puedes pedir otro con <strong>panel nuevo</strong>.</p>
          <p className={estilos.enlacesFila}><Link to="/terminos">Términos de uso</Link><Link to="/privacidad">Privacidad</Link></p>
        </Card>
        <Card aria-labelledby="titulo-equipo">
          <h2 id="titulo-equipo">Soy del jurado o del equipo</h2>
          <form onSubmit={enviar} className={estilos.lista}>
            <label className={estilos.campo}>
              Código de acceso
              <input
                type="password"
                name="codigo"
                autoComplete="off"
                autoCapitalize="none"
                autoCorrect="off"
                spellCheck={false}
                enterKeyHint="go"
                maxLength={400}
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
                aria-invalid={Boolean(error) || undefined}
                aria-describedby={error ? 'error-codigo' : undefined}
              />
            </label>
            {error && (
              <Aviso tono="stock" icono="error" id="error-codigo" role="alert">
                {error}
              </Aviso>
            )}
            <div className={estilos.accionPrincipal}>
              <Button type="submit" ocupado={ocupado}>
                {ocupado ? 'Comprobando…' : 'Entrar'}
              </Button>
            </div>
          </form>
          <p className={estilos.suave}>Con el código verás todas las tiendas, sus paneles y los agentes.</p>
        </Card>
      </div>
    </div>
  )
}
