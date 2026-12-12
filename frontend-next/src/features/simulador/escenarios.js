export const CATALOGO_EJEMPLO = {
  inventario: {
    arroz: { nombre: 'Arroz', unidad: 'saco 5 kg', precio: 22, costo: 18.5, stock: 12, minimo: 5 },
    leche: { nombre: 'Leche evaporada', unidad: 'lata', precio: 5, costo: 4.1, stock: 24, minimo: 6 },
    aceite: { nombre: 'Aceite vegetal', unidad: 'botella 1 L', precio: 9.5, costo: 8, stock: 10, minimo: 4 },
    gaseosa: { nombre: 'Gaseosa', unidad: 'botella 1.5 L', precio: 10.5, costo: 8.6, stock: 18, minimo: 6 },
    fideos: { nombre: 'Fideos', unidad: 'paquete', precio: 3.2, costo: 2.5, stock: 30, minimo: 10 },
  },
  fiados: { Rosa: 12, 'Don Pedro': 25 },
}

export const ESCENARIOS = [
  { etiqueta: 'Venta', texto: 'Vendí 2 leches y 1 arroz' },
  { etiqueta: 'Fiado', texto: 'Le fié 3 fideos a Don Pedro' },
  { etiqueta: 'Abono', texto: 'Rosa me pagó 5 soles' },
  { etiqueta: 'Gasto', texto: 'Pagué 85 soles de luz' },
  { etiqueta: 'Consulta', texto: '¿Cuánto vendí hoy?' },
  { etiqueta: 'Ambiguo', texto: 'Vendí 3 de esos' },
]
