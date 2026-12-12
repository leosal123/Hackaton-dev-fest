import { createBrowserRouter } from 'react-router'
import { Layout } from './Layout.jsx'

export const rutas = [
  {
    path: '/',
    Component: Layout,
    children: [
      { index: true, lazy: () => import('../features/panel/PanelPage.jsx') },
      { path: 'tiendas', lazy: () => import('../features/tiendas/TiendasPage.jsx') },
      { path: 'agentes', lazy: () => import('../features/agentes/AgentesPage.jsx') },
      { path: 'simulador', lazy: () => import('../features/simulador/SimuladorPage.jsx') },
    ],
  },
]

export const router = createBrowserRouter(rutas)
