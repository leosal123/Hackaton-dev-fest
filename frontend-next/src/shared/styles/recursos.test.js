import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { CLAVE_TEMA } from '../tema/tema.js'

const raiz = process.cwd()
const leer = (ruta) => readFileSync(join(raiz, ruta), 'utf8')
const tokens = leer('src/shared/styles/tokens.css')
const fuentes = leer('src/shared/styles/fuentes.css')
const html = leer('index.html')

const archivosCss = (carpeta) =>
  readdirSync(carpeta).flatMap((nombre) => {
    const ruta = join(carpeta, nombre)
    if (statSync(ruta).isDirectory()) return archivosCss(ruta)
    return ruta.endsWith('.css') ? [ruta] : []
  })

describe('breakpoints', () => {
  it('toda media query min-width usa un breakpoint declarado', () => {
    const declarados = new Set([...tokens.matchAll(/--bp-[\w]+:\s*([\d.]+rem)/g)].map(([, valor]) => valor))
    const usados = archivosCss(join(raiz, 'src')).flatMap((ruta) =>
      [...readFileSync(ruta, 'utf8').matchAll(/min-width:\s*([\d.]+rem)/g)].map(([, valor]) => valor),
    )
    expect(declarados.size).toBeGreaterThan(0)
    expect(usados.filter((valor) => !declarados.has(valor))).toEqual([])
  })
})

describe('movimiento', () => {
  it('prefers-reduced-motion anula todas las duraciones', () => {
    const duraciones = [...tokens.matchAll(/--(dur-\d):\s*\d+ms/g)].map(([, nombre]) => nombre)
    const bloque = /@media \(prefers-reduced-motion: reduce\)\s*{([\s\S]*?)\r?\n}(?:\r?\n|$)/.exec(tokens)?.[1] ?? ''
    expect(duraciones.length).toBeGreaterThan(0)
    for (const nombre of duraciones) expect(bloque).toMatch(new RegExp(`--${nombre}:\\s*0\\.01ms`))
  })
})

describe('fuentes', () => {
  const urls = [...fuentes.matchAll(/url\("(\/fonts\/[^"]+)"\)\s*format\("woff2"\)/g)].map(([, ruta]) => ruta)

  it('son woff2 autohospedados, existen y usan font-display swap', () => {
    expect(urls.length).toBeGreaterThan(0)
    for (const ruta of urls) expect(existsSync(join(raiz, 'public', ruta))).toBe(true)
    expect(fuentes.match(/@font-face/g)).toHaveLength(urls.length)
    expect(fuentes.match(/font-display:\s*swap/g)).toHaveLength(urls.length)
  })

  it('solo se precarga una fuente en el HTML', () => {
    expect(html.match(/rel="preload"[^>]*as="font"/g)).toHaveLength(1)
  })
})

describe('tema sin scripts en línea', () => {
  it('index.html no contiene scripts inline ni handlers en atributos', () => {
    const scripts = [...html.matchAll(/<script\b([^>]*)>/g)].map(([, atributos]) => atributos)
    expect(scripts.every((atributos) => /\bsrc=/.test(atributos))).toBe(true)
    expect(html).not.toMatch(/\son\w+=/)
  })

  it('el script externo usa la misma clave de almacenamiento que la aplicación', () => {
    expect(leer('public/tema.js')).toContain(`'${CLAVE_TEMA}'`)
  })
})
