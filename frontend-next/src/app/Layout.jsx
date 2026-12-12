import { NavLink, Outlet, useNavigation } from 'react-router'
import { Icono } from '../shared/ui/Icono.jsx'
import { Marca } from '../shared/ui/Marca.jsx'
import { SelectorTema } from '../shared/ui/SelectorTema.jsx'
import estilos from './Layout.module.css'

const enlaces = [
  { to: '/', label: 'Panel', icono: 'panel', end: true },
  { to: '/tiendas', label: 'Tiendas', icono: 'tienda' },
  { to: '/agentes', label: 'Agentes', icono: 'agentes' },
  { to: '/simulador', label: 'Simulador', icono: 'simulador' },
]

export function Layout() {
  const navigation = useNavigation()

  return (
    <div className={estilos.app}>
      <header className={estilos.cabecera}>
        <span className={estilos.marca}>
          <Marca />
          GemMype
        </span>
        <div className={estilos.acciones}>
          <output className={estilos.estado}>{navigation.state === 'idle' ? null : 'Cargando…'}</output>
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
      <main className={estilos.principal}>
        <Outlet />
      </main>
    </div>
  )
}
