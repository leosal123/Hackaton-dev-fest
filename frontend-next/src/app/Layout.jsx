import { NavLink, Outlet } from 'react-router'

const enlaces = [
  { to: '/', label: 'Panel', end: true },
  { to: '/tiendas', label: 'Tiendas' },
  { to: '/agentes', label: 'Agentes' },
  { to: '/simulador', label: 'Simulador' },
]

export function Layout() {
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
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
