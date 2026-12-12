export async function comprimirImagen(archivo, ladoMax = 1600, calidad = 0.7) {
  if (!archivo.type.startsWith('image/')) throw new Error('El archivo no es una imagen.')
  const mapa = await createImageBitmap(archivo)
  const escala = Math.min(1, ladoMax / Math.max(mapa.width, mapa.height))
  const lienzo = document.createElement('canvas')
  lienzo.width = Math.round(mapa.width * escala)
  lienzo.height = Math.round(mapa.height * escala)
  lienzo.getContext('2d').drawImage(mapa, 0, 0, lienzo.width, lienzo.height)
  mapa.close?.()
  const blob = await new Promise((resolver) => lienzo.toBlob(resolver, 'image/jpeg', calidad))
  if (!blob) throw new Error('No se pudo procesar la imagen.')
  return new File([blob], 'foto.jpg', { type: 'image/jpeg' })
}

const TIPOS_AUDIO = ['audio/ogg;codecs=opus', 'audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']

export async function iniciarGrabacion() {
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
    throw new Error('Este navegador no puede grabar audio.')
  }
  const flujo = await navigator.mediaDevices.getUserMedia({ audio: true })
  const tipo = TIPOS_AUDIO.find((t) => MediaRecorder.isTypeSupported(t)) ?? ''
  const grabadora = new MediaRecorder(flujo, tipo ? { mimeType: tipo } : undefined)
  const trozos = []
  grabadora.ondataavailable = (e) => e.data.size && trozos.push(e.data)
  grabadora.start()
  return {
    detener: () =>
      new Promise((resolver) => {
        grabadora.onstop = () => {
          flujo.getTracks().forEach((t) => t.stop())
          const mime = (grabadora.mimeType || 'audio/webm').split(';')[0]
          resolver(new File(trozos, `nota.${mime.includes('ogg') ? 'ogg' : mime.includes('mp4') ? 'm4a' : 'webm'}`, { type: mime }))
        }
        grabadora.stop()
      }),
  }
}
