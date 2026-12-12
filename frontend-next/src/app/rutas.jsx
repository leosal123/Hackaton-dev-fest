import { Navigate, useLocation } from 'react-router'
import { Cargando } from './Cargando.jsx'
import { Layout } from './Layout.jsx'
import { NoEncontrada } from './NoEncontrada.jsx'
import { PantallaError } from './PantallaError.jsx'

const muestra = import.meta.env.DEV ? [{ path: 'dev/muestra', lazy: () => import('../dev/Muestra.jsx') }] : []

function PanelAnterior() {
  const { search } = useLocation()
  return <Navigate to={{ pathname: '/panel', search }} replace />
}

export const rutas = [
  {
    path: '/',
    Component: Layout,
    ErrorBoundary: PantallaError,
    HydrateFallback: Cargando,
    children: [
      {
        ErrorBoundary: PantallaError,
        children: [
          { index: true, lazy: () => import('../features/inicio/InicioPage.jsx') },
          { path: 'como-funciona', lazy: () => import('../features/como-funciona/ComoFuncionaPage.jsx') },
          { path: 'entrar', lazy: () => import('../features/acceso/EntradaPage.jsx') },
          { path: 'terminos', lazy: () => import('../features/informacion/InformacionPage.jsx') },
          { path: 'privacidad', lazy: () => import('../features/informacion/InformacionPage.jsx') },
          { path: 'panel', lazy: () => import('../features/panel/PanelPage.jsx') },
          { path: 'tiendas', lazy: () => import('../features/tiendas/TiendasPage.jsx') },
          { path: 'agentes', lazy: () => import('../features/agentes/AgentesPage.jsx') },
          { path: 'simulador', lazy: () => import('../features/simulador/SimuladorPage.jsx') },
          { path: 'panel.html', Component: PanelAnterior },
          ...muestra,
          { path: '*', Component: NoEncontrada },
        ],
      },
    ],
  },
]
