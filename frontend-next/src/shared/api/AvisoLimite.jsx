import { useSyncExternalStore } from 'react'
import { Icono } from '../ui/Icono.jsx'
import estilos from '../ui/Pagina.module.css'
import { leerAviso, olvidarAviso, suscribirAviso } from './cliente.js'

export function AvisoLimite() {
  const texto = useSyncExternalStore(suscribirAviso, leerAviso, leerAviso)
  if (!texto) return null
  return (
    <output className={estilos.aviso} data-tono="stock">
      <Icono nombre="aviso" tamano={20} />
      <span>{texto}</span>
      <button type="button" onClick={olvidarAviso}>
        Cerrar
      </button>
    </output>
  )
}
