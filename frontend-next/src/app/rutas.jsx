import { Cargando } from './Cargando.jsx'
import { Layout } from './Layout.jsx'
import { NoEncontrada } from './NoEncontrada.jsx'
import { PantallaError } from './PantallaError.jsx'

const muestra = import.meta.env.DEV ? [{ path: 'dev/muestra', lazy: () => import('../dev/Muestra.jsx') }] : []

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
          { index: true, lazy: () => import('../features/panel/PanelPage.jsx') },
          { path: 'tiendas', lazy: () => import('../features/tiendas/TiendasPage.jsx') },
          { path: 'agentes', lazy: () => import('../features/agentes/AgentesPage.jsx') },
          { path: 'simulador', lazy: () => import('../features/simulador/SimuladorPage.jsx') },
          ...muestra,
          { path: '*', Component: NoEncontrada },
        ],
      },
    ],
  },
]
