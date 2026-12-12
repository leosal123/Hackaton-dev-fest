import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { beforeEach, describe, expect, it } from 'vitest'
import {
  RETENCION_EJECUCIONES,
  aplicarEvento,
  estadoDeEjecucion,
  incorporarTrama,
  leerEjecuciones,
  reiniciarEjecuciones,
} from './ejecuciones.js'

const TIENDA = 'abc123abc123'

function inicio(id, resumen = 'Mensaje recibido') {
  return {
    id,
    tienda: TIENDA,
    resumen,
    ts: 1_700_000_000_000,
    agente: null,
    modelo: null,
    ms: 0,
    tokens: null,
    estado: 'en_curso',
    paso: 0,
    herramientas: null,
  }
}

function paso(cambios) {
  return {
    id: 'ej-1',
    tienda: TIENDA,
    resumen: 'Paso',
    ts: 1_700_000_000_100,
    agente: 'percepcion',
    modelo: 'gemini-flash-lite',
    ms: 0,
    tokens: null,
    estado: 'en_curso',
    paso: 1,
    herramientas: null,
    ...cambios,
  }
}

beforeEach(() => {
  reiniciarEjecuciones()
})

describe('aplicarEvento', () => {
  it('arma entrada, percepción, orquestador, validador y persistencia con modelo, ms y tokens', () => {
    let lista = aplicarEvento([], 'ejecucion.inicio', inicio('ej-1', 'Audio recibido'))
    lista = aplicarEvento(lista, 'ejecucion.paso', paso({ resumen: 'Transcribiendo' }))
    lista = aplicarEvento(lista, 'ejecucion.paso', paso({
      estado: 'ok',
      ms: 1840,
      tokens: { entrada: 950, salida: 60 },
      resumen: 'Audio transcrito',
    }))
    lista = aplicarEvento(lista, 'ejecucion.paso', paso({
      agente: 'orquestador',
      paso: 2,
      estado: 'ok',
      ms: 640,
      tokens: { entrada: 812, salida: 96 },
      resumen: '2 propuestas',
      herramientas: [
        { nombre: 'registrar_venta', estado: 'propuesta', motivo: null },
        { nombre: 'registrar_fiado', estado: 'propuesta', motivo: null },
      ],
    }))
    lista = aplicarEvento(lista, 'ejecucion.paso', paso({
      agente: 'validador',
      modelo: null,
      paso: 3,
      estado: 'ok',
      ms: 2,
      tokens: null,
      resumen: 'Revisó 2 herramientas',
      herramientas: [
        { nombre: 'registrar_venta', estado: 'aceptada', motivo: null },
        { nombre: 'registrar_fiado', estado: 'descartada', motivo: 'fuera_de_catalogo' },
      ],
    }))
    lista = aplicarEvento(lista, 'ejecucion.paso', paso({
      agente: 'persistencia',
      modelo: null,
      paso: 4,
      estado: 'ok',
      ms: 90,
      tokens: null,
      resumen: 'Guardó 1 operación',
    }))
    lista = aplicarEvento(lista, 'ejecucion.fin', {
      ...inicio('ej-1'),
      resumen: 'Listo',
      ms: 3100,
      tokens: { entrada: 1762, salida: 156 },
      estado: 'ok',
    })

    expect(lista).toHaveLength(1)
    expect(lista[0].entrada).toBe('Audio recibido')
    expect(lista[0].estado).toBe('ok')
    expect(lista[0].ms).toBe(3100)
    expect(lista[0].tokens).toEqual({ entrada: 1762, salida: 156 })
    expect(lista[0].pasos.map((p) => p.agente)).toEqual(['percepcion', 'orquestador', 'validador', 'persistencia'])
    expect(lista[0].pasos[0]).toMatchObject({ modelo: 'gemini-flash-lite', ms: 1840, tokens: { entrada: 950, salida: 60 }, estado: 'ok' })
    expect(lista[0].pasos[1].herramientas.map((h) => h.estado)).toEqual(['propuesta', 'propuesta'])
    expect(lista[0].pasos[2].herramientas[1]).toMatchObject({ estado: 'descartada', motivo: 'fuera_de_catalogo' })
    expect(lista[0].pasos[2].modelo).toBeNull()
    expect(lista[0].pasos[2].tokens).toBeNull()
  })

  it('reemplaza el paso en curso y un inicio repetido borra los pasos previos', () => {
    let lista = aplicarEvento([], 'ejecucion.inicio', inicio('ej-1'))
    lista = aplicarEvento(lista, 'ejecucion.paso', paso({}))
    lista = aplicarEvento(lista, 'ejecucion.paso', paso({ estado: 'ok', ms: 10, tokens: { entrada: 1, salida: 1 } }))
    expect(lista[0].pasos).toHaveLength(1)
    expect(lista[0].pasos[0].estado).toBe('ok')

    lista = aplicarEvento(lista, 'ejecucion.inicio', inicio('ej-1', 'Reintento'))
    expect(lista[0].entrada).toBe('Reintento')
    expect(lista[0].pasos).toEqual([])
    expect(lista[0].estado).toBe('en_curso')
  })

  it('marca como interrumpida la ejecución abierta cuando empieza otra', () => {
    let lista = aplicarEvento([], 'ejecucion.inicio', inicio('ej-1'))
    lista = aplicarEvento(lista, 'ejecucion.inicio', inicio('ej-2', 'Siguiente'))
    expect(lista.map((e) => [e.id, e.estado])).toEqual([['ej-2', 'en_curso'], ['ej-1', 'interrumpida']])
    expect(estadoDeEjecucion(lista[0], true)).toBe('en_curso')
    expect(estadoDeEjecucion(lista[1], true)).toBe('interrumpida')
    expect(estadoDeEjecucion(lista[0], false)).toBe('interrumpida')
  })

  it('sin fin y sin conexión la ejecución abierta se ve interrumpida', () => {
    const [abierta] = aplicarEvento([], 'ejecucion.inicio', inicio('ej-1'))
    expect(estadoDeEjecucion(abierta, false)).toBe('interrumpida')
    expect(estadoDeEjecucion({ ...abierta, estado: 'ok' }, false)).toBe('ok')
  })

  it('conserva solo las ejecuciones recientes', () => {
    let lista = []
    for (let i = 0; i < RETENCION_EJECUCIONES + 3; i += 1) lista = aplicarEvento(lista, 'ejecucion.inicio', inicio(`ej-${i}`))
    expect(lista).toHaveLength(RETENCION_EJECUCIONES)
    expect(lista[0].id).toBe(`ej-${RETENCION_EJECUCIONES + 2}`)
    expect(lista.some((e) => e.id === 'ej-0')).toBe(false)
  })

  it('ignora tramas rotas y eventos que no son de ejecución', () => {
    incorporarTrama({ event: 'ejecucion.paso', data: '{' })
    incorporarTrama({ event: 'otro', data: '{"id":"ej-1"}' })
    incorporarTrama({ event: 'ejecucion.paso', data: JSON.stringify(paso({ agente: 'desconocido' })) })
    expect(leerEjecuciones()).toEqual([])
    incorporarTrama({ event: 'ejecucion.inicio', data: JSON.stringify(inicio('ej-9', 'En vivo')) })
    expect(leerEjecuciones()[0].entrada).toBe('En vivo')
  })
})

it('la animación del flujo solo usa transform y opacity', () => {
  const css = readFileSync(resolve('src/features/agentes/Agentes.module.css'), 'utf8')
  const frames = css.slice(css.indexOf('@keyframes'))
  expect(frames).toMatch(/transform:/)
  expect(frames).toMatch(/opacity:/)
  expect(frames).not.toMatch(/\b(width|height|top|left|right|bottom|background|color|margin|padding|border|filter)\s*:/)
})
