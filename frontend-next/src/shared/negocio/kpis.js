import { esHoy, horaLima } from '../format/fecha.js'

const VENTAS = new Set(['venta', 'fiado'])
const SALIDAS = new Set(['gasto', 'compra'])
const redondear = (n) => Math.round(n * 100) / 100

export const stockBajo = (p) => p.minimo > 0 && p.stock <= p.minimo

const movimientosDeHoy = (d) => d.movimientos.filter((m) => esHoy(m.ts, d.ahora))

export function kpisHoy(d) {
  const hoy = movimientosDeHoy(d)
  const suma = (tipos, campo = 'monto') => redondear(hoy.filter((m) => tipos.has(m.tipo)).reduce((a, m) => a + (m[campo] || 0), 0))
  const deudas = Object.values(d.fiados)
  return {
    ventas: suma(VENTAS),
    credito: suma(new Set(['fiado'])),
    gastos: suma(SALIDAS),
    margen: suma(VENTAS, 'margen'),
    porCobrar: redondear(deudas.reduce((a, v) => a + v, 0)),
    clientes: deudas.length,
  }
}

export function ventasPorHora(d) {
  const porHora = new Map()
  for (const m of movimientosDeHoy(d)) {
    if (!VENTAS.has(m.tipo)) continue
    const h = horaLima(m.ts)
    porHora.set(h, (porHora.get(h) || 0) + (m.monto || 0))
  }
  if (porHora.size === 0) return []
  const horas = [...porHora.keys()]
  const inicio = Math.max(0, Math.min(...horas) - 1)
  const fin = Math.min(23, Math.max(...horas) + 1)
  return Array.from({ length: fin - inicio + 1 }, (_, i) => ({ hora: inicio + i, monto: redondear(porHora.get(inicio + i) || 0) }))
}

export function ventasPorProducto(d, cuantos = 5) {
  const total = new Map()
  for (const m of movimientosDeHoy(d)) {
    if (!VENTAS.has(m.tipo) || !m.producto || !d.inventario[m.producto]) continue
    total.set(m.producto, (total.get(m.producto) || 0) + (m.monto || 0))
  }
  return [...total]
    .map(([clave, monto]) => ({ clave, nombre: d.inventario[clave].nombre, monto: redondear(monto) }))
    .sort((a, b) => b.monto - a.monto)
    .slice(0, cuantos)
}
