import { Link, NavLink, Outlet, useLocation, useNavigation } from 'react-router'
import { useAnchoMinimo } from '../shared/hooks/useAnchoMinimo.js'
import { AvisoLimite } from '../shared/api/AvisoLimite.jsx'
import { useSesion } from '../shared/sesion/SesionContext.jsx'
import { Icono } from '../shared/ui/Icono.jsx'
import { Marca } from '../shared/ui/Marca.jsx'
import { SelectorTema } from '../shared/ui/SelectorTema.jsx'
import estilos from './Layout.module.css'

const PUBLICOS = [
  { to: '/', label: 'Inicio', icono: 'tienda', end: true },
  { to: '/como-funciona', label: 'Cómo funciona', icono: 'agentes' },
  { to: '/simulador', label: 'Probar', icono: 'simulador' },
  { to: '/entrar', label: 'Entrar', icono: 'panel' },
]

const PRIVADOS = {
  dueno: [
    { to: '/panel', label: 'Mi tienda', icono: 'panel' },
    { to: '/agentes', label: 'Agentes', icono: 'agentes' },
    { to: '/simulador', label: 'Simulador', icono: 'simulador' },
  ],
  equipo: [
    { to: '/tiendas', label: 'Tiendas', icono: 'tienda' },
    { to: '/panel', label: 'Panel', icono: 'panel' },
    { to: '/agentes', label: 'Agentes', icono: 'agentes' },
    { to: '/simulador', label: 'Simulador', icono: 'simulador' },
  ],
}

function LayoutPublico() {
  const navigation = useNavigation()
  const { pathname } = useLocation()
  const ancha = useAnchoMinimo(48)
  const navegacion = (
    <nav className={ancha ? estilos.navPildora : estilos.navMovil} aria-label="Principal">
      {PUBLICOS.filter((e) => e.to !== '/entrar').map(({ to, label, end }) => (
        <NavLink key={to} to={to} end={end} className={estilos.enlaceP}>
          {label}
        </NavLink>
      ))}
    </nav>
  )
  return (
    <div className={estilos.publico}>
      <a className={estilos.saltar} href="#contenido">
        Saltar al contenido
      </a>
      <header className={estilos.pildora}>
        <Link to="/" className={estilos.marca}>
          <Marca />
          GemMype
        </Link>
        {ancha && navegacion}
        <div className={estilos.accionesP}>
          <output className={estilos.estado}>{navigation.state === 'idle' ? null : 'Cargando…'}</output>
          <SelectorTema />
          <NavLink to="/entrar" className={estilos.entrar}>
            Entrar
          </NavLink>
        </div>
      </header>
      {!ancha && navegacion}
      <main id="contenido" className={pathname === '/' ? estilos.completo : estilos.contenido}>
        <AvisoLimite />
        <Outlet />
      </main>
      <footer className={estilos.pie}>
        <div className={estilos.pieInterior}>
          <div>
            <Link to="/" className={estilos.pieMarca}><Marca tamano={28} /> GemMype</Link>
            <p className={estilos.pieTexto}>Tu negocio al día por WhatsApp.</p>
          </div>
          <nav aria-label="Producto" className={estilos.pieColumna}>
            <strong>Producto</strong>
            <Link to="/como-funciona">Cómo funciona</Link>
            <Link to="/simulador">Simulador</Link>
            <Link to="/entrar">Activar mi panel</Link>
          </nav>
          <nav aria-label="Información" className={estilos.pieColumna}>
            <strong>Información</strong>
            <Link to="/terminos">Términos de uso</Link>
            <Link to="/privacidad">Privacidad</Link>
            <a href="mailto:sleonardo.contacto@gmail.com">Contacto</a>
          </nav>
        </div>
      </footer>
    </div>
  )
}

export function Layout() {
  const navigation = useNavigation()
  const { tipo, salir } = useSesion()
  const enlaces = tipo ? PRIVADOS[tipo] : PUBLICOS
  if (!tipo) return <LayoutPublico />

  return (
    <div className={estilos.app}>
      <a className={estilos.saltar} href="#contenido">
        Saltar al contenido
      </a>
      <header className={estilos.cabecera}>
        <Link to="/" className={estilos.marca}>
          <Marca />
          GemMype
        </Link>
        <div className={estilos.acciones}>
          <output className={estilos.estado}>{navigation.state === 'idle' ? null : 'Cargando…'}</output>
          {tipo && (
            <span className={estilos.modo}>{tipo === 'equipo' ? 'Equipo / jurado' : 'Dueño'}</span>
          )}
          {tipo && (
            <button type="button" className={estilos.salir} onClick={salir}>
              Salir
            </button>
          )}
          <SelectorTema />
        </div>
      </header>
      <nav className={estilos.nav} aria-label="Principal">
        {enlaces.map(({ to, label, icono, end }) => (
          <NavLink key={to} to={to} end={end} className={estilos.enlace}>
            <span className={estilos.icono}>
              <Icono nombre={icono} tamano={22} />
            </span>
            {label}
          </NavLink>
        ))}
      </nav>
      <main id="contenido" className={estilos.principal}>
        <AvisoLimite />
        <Outlet />
      </main>
    </div>
  )
}
