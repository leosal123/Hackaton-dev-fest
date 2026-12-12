const BASE_API = (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '')

export class ErrorApi extends Error {
  constructor(status, mensaje) {
    super(mensaje)
    this.name = 'ErrorApi'
    this.status = status
  }
}

const MENSAJES = {
  401: 'El enlace o el código ya no es válido.',
  404: 'No encontramos esa tienda.',
  409: 'Esta operación ya se había registrado.',
  422: 'Los datos no son válidos.',
  429: 'Demasiadas solicitudes. Espera un minuto.',
}

export async function pedir(ruta, { cabeceras = {}, metodo = 'GET', cuerpo, formulario, senal } = {}) {
  let respuesta
  try {
    respuesta = await fetch(`${BASE_API}${ruta}`, {
      method: metodo,
      cache: 'no-store',
      credentials: 'omit',
      signal: senal ?? AbortSignal.timeout(45_000),
      headers: { Accept: 'application/json', ...(cuerpo ? { 'Content-Type': 'application/json' } : {}), ...cabeceras },
      body: cuerpo ? JSON.stringify(cuerpo) : formulario,
    })
  } catch {
    throw new ErrorApi(0, 'Sin conexión con el servidor.')
  }
  const datos = await respuesta.json().catch(() => null)
  if (!respuesta.ok) {
    const detalle = typeof datos?.detail === 'string' ? datos.detail : null
    throw new ErrorApi(respuesta.status, detalle ?? MENSAJES[respuesta.status] ?? 'Algo salió mal en el servidor.')
  }
  if (datos === null) {
    throw new ErrorApi(respuesta.status, 'El servidor no devolvió una respuesta JSON válida.')
  }
  return datos
}
