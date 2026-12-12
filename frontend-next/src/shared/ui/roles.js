export const roles = {
  stock: { etiqueta: 'Stock bajo', icono: 'stock' },
  fiado: { etiqueta: 'Fiado', icono: 'fiado' },
  ganancia: { etiqueta: 'Ganancia', icono: 'ganancia' },
  percepcion: { etiqueta: 'Percepción', icono: 'ojo' },
  orquestador: { etiqueta: 'Orquestador', icono: 'chispa' },
  validador: { etiqueta: 'Validador', icono: 'escudo' },
  persistencia: { etiqueta: 'Persistencia', icono: 'archivo' },
}

export const estados = {
  ok: { tono: 'ganancia', etiqueta: 'Listo', icono: 'ok' },
  error: { tono: 'stock', etiqueta: 'Error', icono: 'error' },
  en_curso: { tono: 'neutro', etiqueta: 'En curso', icono: 'curso' },
  omitido: { tono: 'neutro', etiqueta: 'Omitido', icono: 'omitido' },
  propuesta: { tono: 'neutro', etiqueta: 'Propuesta', icono: 'propuesta' },
  aceptada: { tono: 'ganancia', etiqueta: 'Aceptada', icono: 'ok' },
  descartada: { tono: 'stock', etiqueta: 'Descartada', icono: 'error' },
  interrumpida: { tono: 'stock', etiqueta: 'Interrumpida', icono: 'error' },
}
