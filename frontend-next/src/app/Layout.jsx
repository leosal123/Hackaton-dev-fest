import { NavLink, Outlet, useNavigation } from 'react-router'

const enlaces = [
  { to: '/', label: 'Panel', end: true },
  { to: '/tiendas', label: 'Tiendas' },
  { to: '/agentes', label: 'Agentes' },
  { to: '/simulador', label: 'Simulador' },
]

export function Layout() {
  const navigation = useNavigation()

  return (
    <>
      <header>
        <nav aria-label="Principal">
          {enlaces.map(({ to, label, end }) => (
            <NavLink key={to} to={to} end={end}>
              {label}
            </NavLink>
          ))}
        </nav>
        <output>{navigation.state === 'idle' ? null : 'Cargando…'}</output>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
