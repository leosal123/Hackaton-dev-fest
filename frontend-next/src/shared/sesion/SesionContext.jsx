import { createContext, use, useCallback, useEffect, useState } from 'react'
import { claveCache } from '../../app/query-client.js'
import { alCredencialInvalida } from '../api/cliente.js'
import { borrarSesion, cabecerasDe, guardarSesion, huella, leerFragmento, leerSesion, limpiarFragmento } from './almacen.js'

const Contexto = createContext(null)

function sesionInicial() {
  const delEnlace = leerFragmento()
  if (delEnlace) {
    guardarSesion(delEnlace)
    limpiarFragmento()
    return delEnlace
  }
  return leerSesion()
}

export function SesionProvider({ children, alSalir }) {
  const [sesion, setSesion] = useState(sesionInicial)

  const entrar = (nueva) => {
    guardarSesion(nueva)
    setSesion(nueva)
  }
  const salir = useCallback(() => {
    const clave = claveCache(sesion ? huella(sesion.tipo + sesion.valor) : null)
    borrarSesion()
    setSesion(null)
    alSalir?.(clave)
  }, [sesion, alSalir])

  useEffect(() => alCredencialInvalida(salir), [salir])

  const valor = {
    sesion,
    tipo: sesion ? (sesion.tipo === 't' ? 'dueno' : 'equipo') : null,
    huella: sesion ? huella(sesion.tipo + sesion.valor) : null,
    cabeceras: cabecerasDe(sesion),
    entrar,
    salir,
  }
  return <Contexto value={valor}>{children}</Contexto>
}

export function useSesion() {
  const valor = use(Contexto)
  if (!valor) throw new Error('useSesion necesita SesionProvider')
  return valor
}
