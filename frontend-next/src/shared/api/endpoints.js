import { pedir } from './cliente.js'

export const CAMINOS = ['/api/panel', '/api/tiendas', '/api/panel/comandos', '/api/salud', '/api/mensaje', '/api/panel/eventos']

export const obtenerPanel = (cabeceras, tienda) =>
  pedir(tienda ? `/api/panel?tienda=${encodeURIComponent(tienda)}` : '/api/panel', { cabeceras })

export const obtenerTiendas = (cabeceras) => pedir('/api/tiendas', { cabeceras })

export const enviarComando = (cabeceras, tienda, comando) =>
  pedir(tienda ? `/api/panel/comandos?tienda=${encodeURIComponent(tienda)}` : '/api/panel/comandos', {
    cabeceras,
    metodo: 'POST',
    cuerpo: comando,
  })

export const obtenerSalud = () => pedir('/api/salud')

export function enviarMensaje({ texto, contexto, archivo }) {
  const formulario = new FormData()
  if (texto) formulario.append('texto', texto)
  if (contexto) formulario.append('contexto', JSON.stringify(contexto))
  if (archivo) formulario.append('archivo', archivo, archivo.name || 'archivo')
  return pedir('/api/mensaje', { metodo: 'POST', formulario, senal: AbortSignal.timeout(90_000) })
}
