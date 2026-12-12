const ahora = Date.now()
const kpis = { ventas: 10, credito: 0, gastos: 85, margen: 2, por_cobrar: 12, movimientos: 2, parcial: false }
export const PANEL = {
  vacio: false,
  modo: 'admin',
  id: 'abc123abc123',
  simulada: true,
  perfil: { etapa: 'listo', rubro: 'bodega', rubro_nombre: 'Bodega', nombre: 'Bodega Doña Rosa' },
  telefono: '',
  inventario: {
    arroz: { nombre: 'Arroz', unidad: 'saco', precio: 22, costo: 18.5, stock: 12, minimo: 5 },
    leche: { nombre: 'Leche', unidad: 'lata', precio: 5, costo: 4, stock: 2, minimo: 6 },
  },
  fiados: { Rosa: 12 },
  movimientos: [
    { id: 'm1', ts: ahora, origen: 'texto', tipo: 'venta', descripcion: '2 × Leche', monto: 10, margen: 2, producto: 'leche', cantidad: 2 },
    { id: 'm2', ts: ahora, origen: 'texto', tipo: 'gasto', descripcion: '=Luz', monto: 85 },
  ],
  kpis,
  alertas: [{ id: 'a1', ts: ahora, texto: 'Stock bajo: Leche' }],
  chat: [{ id: 'c1', ts: ahora, rol: 'dueno', tipo: 'texto', texto: 'Vendí *2* leches' }],
  traza: [{ id: 't1', ts: ahora, origen: 'texto', modelo: 'gemini', ms: 900, intencion: 'venta', transcripcion: '', llamadas: [{ nombre: 'registrar_venta', args: '{"producto":"leche"}' }], descartadas: [] }],
  ahora,
}

export const TIENDAS = {
  tiendas: [{ id: 'abc123abc123', nombre: 'Bodega Doña Rosa', rubro: 'bodega', rubro_nombre: 'Bodega', etapa: 'listo', telefono: '', simulada: true, kpis, movimientos: 2, productos: 2, stock_bajo: 1, ultima: ahora, creado: ahora }],
  totales: { tiendas: 1, simuladas: 1, ventas_hoy: 10, ventas_hoy_parciales: false, movimientos: 2 },
  config: { registro_abierto: true, cuota_dia: 150, max_tiendas: 50 },
  ahora,
}
