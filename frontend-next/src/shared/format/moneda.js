const formato = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' })

export function partesImporte(valor) {
  if (!Number.isFinite(valor)) return null
  const partes = formato.formatToParts(valor)
  return {
    negativo: partes.some(({ type }) => type === 'minusSign'),
    cifras: partes
      .filter(({ type }) => type !== 'currency' && type !== 'literal' && type !== 'minusSign')
      .map(({ value }) => value)
      .join(''),
  }
}

export const formatearImporte = (valor) => {
  const partes = partesImporte(valor)
  if (!partes) return '—'
  return `${partes.negativo ? '−' : ''}S/ ${partes.cifras}`
}
