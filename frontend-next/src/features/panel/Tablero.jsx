import { useState } from 'react'
import { useAnchoMinimo } from '../../shared/hooks/useAnchoMinimo.js'
import { Tabs } from '../../shared/ui/Tabs.jsx'
import propios from './Panel.module.css'

const SECCIONES = [
  { id: 'chat', etiqueta: 'Chat' },
  { id: 'agentes', etiqueta: 'Agentes' },
  { id: 'resumen', etiqueta: 'Resumen' },
]

export function Tablero({ chat, agentes, resumen }) {
  const ancha = useAnchoMinimo(48)
  const [vista, setVista] = useState('resumen')

  if (!ancha) {
    return (
      <Tabs etiqueta="Secciones del panel" valor={vista} onCambio={setVista} opciones={SECCIONES}>
        <div className={propios.pestana} key={vista}>{{ chat, agentes, resumen }[vista]}</div>
      </Tabs>
    )
  }
  return (
    <div className={propios.tablero}>
      <div className={propios.colChat}>{chat}</div>
      <div className={propios.colAgentes}>{agentes}</div>
      <div className={propios.colResumen}>{resumen}</div>
    </div>
  )
}
