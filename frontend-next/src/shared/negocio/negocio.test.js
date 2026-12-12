import { describe, expect, it } from 'vitest'
import { aplicarOptimista } from '../api/consultas.js'
import { leerFragmento } from '../sesion/almacen.js'
import { PANEL } from '../../test/datos.js'
import { celda, movimientosACsv } from './csv.js'
import { kpisHoy, stockBajo, ventasPorProducto } from './kpis.js'
import { pasosDeMensaje, pasosDeTraza } from './pipeline.js'

describe('kpis', () => {
  it('suma ventas, ganancia, gastos y por cobrar de hoy', () => {
    expect(kpisHoy(PANEL)).toMatchObject({ ventas: 10, margen: 2, gastos: 85, por_cobrar: 12 })
  })
  it('ignora movimientos de otros días', () => {
    const ayer = { ...PANEL, movimientos: PANEL.movimientos.map((m) => ({ ...m, ts: PANEL.ahora - 2 * 86_400_000 })) }
    expect(kpisHoy(ayer).ventas).toBe(0)
  })
  it('detecta stock bajo y ordena lo más vendido', () => {
    expect(stockBajo(PANEL.inventario.leche)).toBe(true)
    expect(ventasPorProducto(PANEL)).toEqual([{ clave: 'leche', nombre: 'Leche', monto: 10 }])
  })
})

describe('csv', () => {
  it('neutraliza fórmulas y escapa comillas', () => {
    expect(celda('=HYPERLINK("x")')).toBe(`"'=HYPERLINK(""x"")"`)
    expect(celda('-2+3')).toBe(`"'-2+3"`)
    expect(movimientosACsv(PANEL.movimientos)).toMatch(/^﻿/)
    expect(movimientosACsv(PANEL.movimientos)).toContain(`"'=Luz"`)
  })
})

describe('sesión desde el enlace', () => {
  it('lee #t= y #k= y rechaza otros fragmentos', () => {
    expect(leerFragmento('#t=abc.def')).toEqual({ tipo: 't', valor: 'abc.def' })
    expect(leerFragmento('#k=clave')).toEqual({ tipo: 'k', valor: 'clave' })
    expect(leerFragmento('#x=1')).toBeNull()
    expect(leerFragmento('#t=%E0%A4%A')).toBeNull()
  })
})

describe('escritura optimista', () => {
  it('ajusta stock y descuenta abonos', () => {
    expect(aplicarOptimista(PANEL, { tipo: 'ajustar_stock', datos: { producto: 'arroz', stock: 3 } }).inventario.arroz.stock).toBe(3)
    const abono = aplicarOptimista(PANEL, { tipo: 'registrar_abono', datos: { cliente: 'Rosa', monto: 5 } })
    expect(abono.fiados.Rosa).toBe(7)
    expect(abono.kpis).toEqual({ ...PANEL.kpis, por_cobrar: 7 })
    expect(aplicarOptimista(PANEL, { tipo: 'registrar_abono', datos: { cliente: 'Rosa', monto: 12 } }).fiados).toEqual({})
  })
})

describe('pipeline de agentes', () => {
  it('convierte una traza en cuatro pasos', () => {
    const pasos = pasosDeTraza({ ...PANEL.traza[0], operaciones_guardadas: 1 })
    expect(pasos.map((p) => p.rol)).toEqual(['percepcion', 'orquestador', 'validador', 'persistencia'])
    expect(pasos[0].estado).toBe('omitido')
    expect(pasos[1].herramientas[0].nombre).toBe('venta')
    expect(pasos[3].estado).toBe('ok')
  })
  it.each([undefined, null, 0])('no deduce operaciones guardadas de las llamadas (%s)', (operaciones_guardadas) => {
    const pasos = pasosDeTraza({ ...PANEL.traza[0], operaciones_guardadas })
    expect(pasos[3].estado).toBe('omitido')
    expect(pasos[3].detalle).not.toContain('Guardó')
  })
  it('en el simulador marca lo descartado y no persiste', () => {
    const pasos = pasosDeMensaje({ llamadas: [{ nombre: 'registrar_venta', args: { producto: 'x' } }], descartadas: ['producto x no existe'], operaciones: [], modelo: 'g', ms: 1, transcripcion: 'hola' }, 'audio')
    expect(pasos[0]).toMatchObject({ estado: 'ok', detalle: 'hola' })
    expect(pasos[2].estado).toBe('error')
    expect(pasos[3].detalle).toBe('No se guardó nada.')
  })
})
