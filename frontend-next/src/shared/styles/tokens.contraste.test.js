import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { join } from 'node:path'
import { contraste, distancia, enGamutSrgb, leerTokens } from './contraste.js'

const tokens = leerTokens(readFileSync(join(process.cwd(), 'src/shared/styles/tokens.css'), 'utf8'))
const modos = ['claro', 'oscuro']
const tonos = ['stock', 'fiado', 'ganancia', 'percepcion', 'orquestador', 'validador', 'persistencia']

const TEXTO = 4.5
const COMPONENTE = 3
const DISTANCIA_MINIMA = 0.08

const pares = [
  ['texto', 'fondo', TEXTO],
  ['texto', 'superficie', TEXTO],
  ['texto', 'hundido', TEXTO],
  ['texto', 'marca-fondo', TEXTO],
  ['texto-suave', 'fondo', TEXTO],
  ['texto-suave', 'superficie', TEXTO],
  ['texto-suave', 'hundido', TEXTO],
  ['marca', 'fondo', TEXTO],
  ['marca', 'superficie', TEXTO],
  ['marca', 'marca-fondo', TEXTO],
  ['marca-sobre', 'marca', TEXTO],
  ['texto', 'menta', TEXTO],
  ['texto-suave', 'menta', TEXTO],
  ['marca', 'menta', TEXTO],
  ['texto', 'acento-fondo', TEXTO],
  ['texto-suave', 'acento-fondo', TEXTO],
  ['acento-sobre', 'acento', TEXTO],
  ...tonos.flatMap((tono) => [
    [`${tono}-tinta`, `${tono}-fondo`, TEXTO],
    [`${tono}-tinta`, 'superficie', TEXTO],
    [`${tono}-tinta`, 'fondo', TEXTO],
  ]),
  ['borde', 'superficie', COMPONENTE],
  ['borde', 'fondo', COMPONENTE],
  ['borde', 'hundido', COMPONENTE],
  ['foco', 'superficie', COMPONENTE],
  ['foco', 'fondo', COMPONENTE],
  ['marca', 'superficie', COMPONENTE],
]

const colorDeTexto = (nombre) =>
  nombre === 'texto' || nombre === 'texto-suave' || nombre === 'marca-sobre' || nombre.endsWith('-tinta')

describe('contraste de los tokens de color', () => {
  it.each(modos)('todos los pares declarados cumplen WCAG AA en modo %s', (modo) => {
    const fallos = pares
      .map(([texto, fondo, minimo]) => ({
        par: `${texto} sobre ${fondo}`,
        minimo,
        valor: contraste(tokens[texto][modo], tokens[fondo][modo]),
      }))
      .filter(({ valor, minimo }) => valor < minimo)
      .map(({ par, minimo, valor }) => `${par}: ${valor.toFixed(2)} < ${minimo}`)
    expect(fallos).toEqual([])
  })

  it('cada color de texto declarado participa en algún par', () => {
    const cubiertos = new Set(pares.map(([texto]) => texto))
    const huerfanos = Object.keys(tokens).filter((nombre) => colorDeTexto(nombre) && !cubiertos.has(nombre))
    expect(huerfanos).toEqual([])
  })

  it.each(modos)('los colores caen dentro del gamut sRGB en modo %s', (modo) => {
    const fuera = Object.entries(tokens)
      .filter(([, valores]) => !enGamutSrgb(valores[modo]))
      .map(([nombre]) => nombre)
    expect(fuera).toEqual([])
  })

  it.each(modos)('las siete tintas de rol se distinguen entre sí en modo %s', (modo) => {
    const cercanos = tonos.flatMap((a, i) =>
      tonos
        .slice(i + 1)
        .map((b) => ({ par: `${a}/${b}`, valor: distancia(tokens[`${a}-tinta`][modo], tokens[`${b}-tinta`][modo]) }))
        .filter(({ valor }) => valor < DISTANCIA_MINIMA),
    )
    expect(cercanos).toEqual([])
  })
})
