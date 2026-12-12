import { Link } from 'react-router'
import { Button } from '../../shared/ui/Button.jsx'
import { Icono } from '../../shared/ui/Icono.jsx'

import { enlaceRegistroWhatsApp } from '../../shared/negocio/registroWhatsApp.js'

export function IconoWhatsApp({ tamano = 22 }) {
  return (
    <svg width={tamano} height={tamano} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">
      <path d="M12.04 2a9.9 9.9 0 0 0-8.5 14.9L2 22l5.25-1.38A9.9 9.9 0 1 0 12.04 2zm0 1.8a8.1 8.1 0 1 1-4.3 15l-.3-.18-3.1.8.83-3.03-.2-.32A8.1 8.1 0 0 1 12.04 3.8z" />
      <path d="M8.6 7.5c-.2 0-.5.1-.7.4-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3.1 4.9 4.3 2.4.9 2.9.7 3.4.7.5-.1 1.7-.7 1.9-1.4.2-.7.2-1.2.2-1.4-.1-.1-.3-.2-.6-.4l-1.9-.9c-.3-.1-.5-.1-.7.1-.2.3-.8 1-.9 1.2-.2.2-.3.2-.6.1-.3-.2-1.2-.4-2.3-1.4-.9-.8-1.4-1.7-1.6-2-.2-.3 0-.4.1-.6l.4-.5c.1-.2.2-.3.3-.5.1-.2 0-.4 0-.5l-.9-2.1c-.2-.5-.5-.5-.7-.5z" />
    </svg>
  )
}

export function BotonRegistro({ variante = 'acento' }) {
  if (enlaceRegistroWhatsApp) {
    return (
      <Button as="a" href={enlaceRegistroWhatsApp} target="_blank" rel="noopener noreferrer" variante={variante} tamano="grande">
        <IconoWhatsApp />
        Empieza gratis por WhatsApp
        <Icono nombre="flecha" tamano={20} />
      </Button>
    )
  }
  return (
    <Button as={Link} to="/entrar" variante={variante} tamano="grande">
      Empieza gratis
    </Button>
  )
}
