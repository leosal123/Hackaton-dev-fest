const CLAVE = 'gemmype.simulador.cola'

export const PASOS_EN_COLA = [
  {
    rol: 'percepcion',
    estado: 'omitido',
    detalle: 'Sin conexión: el mensaje quedó en la cola de este dispositivo. Se enviará a /api/mensaje cuando vuelva la señal.',
  },
  {
    rol: 'orquestador',
    estado: 'omitido',
    detalle: 'Espera la señal. El simulador no interpreta el mensaje en el navegador.',
  },
  {
    rol: 'validador',
    estado: 'omitido',
    detalle: 'Nada que validar hasta que responda el servidor.',
  },
  {
    rol: 'persistencia',
    estado: 'omitido',
    detalle: 'No se guarda nada en ninguna tienda.',
  },
]

export function haySenal({ sinSenal = false, navegadorEnLinea = true } = {}) {
  return !sinSenal && navegadorEnLinea !== false
}

function esItem(item) {
  return Boolean(item) && typeof item.id === 'string' && typeof item.vista === 'string' && typeof item.origen === 'string'
}

export function leerCola(almacen = localStorage) {
  try {
    const datos = JSON.parse(almacen.getItem(CLAVE) || '[]')
    return Array.isArray(datos) ? datos.filter(esItem) : []
  } catch {
    return []
  }
}

export function guardarCola(cola, almacen = localStorage) {
  almacen.setItem(CLAVE, JSON.stringify(cola))
}

function aDataURL(bytes, tipo) {
  let binario = ''
  const bloque = 0x8000
  for (let i = 0; i < bytes.length; i += bloque) binario += String.fromCharCode(...bytes.subarray(i, i + bloque))
  return `data:${tipo || 'application/octet-stream'};base64,${btoa(binario)}`
}

export async function prepararItem({ id, texto = '', origen, vista, archivo }) {
  const base = { id, texto, origen, vista }
  if (!archivo) return base
  const bytes = new Uint8Array(await archivo.arrayBuffer())
  return {
    ...base,
    dataURL: aDataURL(bytes, archivo.type),
    nombreArchivo: archivo.name,
    tipoArchivo: archivo.type,
  }
}

export function archivoDeItem(item) {
  if (!item?.dataURL) return undefined
  const coma = item.dataURL.indexOf(',')
  const meta = item.dataURL.slice(0, coma)
  const datos = item.dataURL.slice(coma + 1)
  const mime = /data:([^;,]+)/.exec(meta)?.[1] || item.tipoArchivo || 'application/octet-stream'
  const binario = atob(datos)
  const bytes = new Uint8Array(binario.length)
  for (let i = 0; i < binario.length; i += 1) bytes[i] = binario.charCodeAt(i)
  return new File([bytes], item.nombreArchivo || 'archivo', { type: item.tipoArchivo || mime })
}
