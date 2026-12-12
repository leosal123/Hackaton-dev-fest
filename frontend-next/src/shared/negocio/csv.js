import { fecha, hora } from '../format/fecha.js'

export function celda(valor) {
  let texto = String(valor ?? '')
  if (/^[=+\-@\t\r]/.test(texto)) texto = `'${texto}`
  return `"${texto.replaceAll('"', '""')}"`
}

export function movimientosACsv(movimientos) {
  const filas = [['Fecha', 'Hora', 'Tipo', 'Descripción', 'Monto (S/)', 'Ganancia (S/)', 'Origen']]
  for (const m of [...movimientos].reverse()) {
    filas.push([fecha(m.ts), hora(m.ts), m.tipo, m.descripcion, (m.monto || 0).toFixed(2), (m.margen || 0).toFixed(2), m.origen])
  }
  return '﻿' + filas.map((fila) => fila.map(celda).join(',')).join('\r\n')
}

export function copiarCsv(movimientos) {
  if (!navigator.clipboard?.writeText) return Promise.reject(new Error('El navegador no permite copiar.'))
  return navigator.clipboard.writeText(movimientosACsv(movimientos))
}

export function descargarCsv(movimientos, hoy = new Date()) {
  const url = URL.createObjectURL(new Blob([movimientosACsv(movimientos)], { type: 'text/csv;charset=utf-8' }))
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = `gemmype-movimientos-${hoy.toISOString().slice(0, 10)}.csv`
  document.body.append(enlace)
  enlace.click()
  enlace.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
