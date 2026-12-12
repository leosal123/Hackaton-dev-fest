const PATRON = /^oklch\(\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\)$/

export function leerOklch(texto) {
  const coincidencia = PATRON.exec(texto.trim())
  if (!coincidencia) throw new Error(`Color OKLCH no válido: ${texto}`)
  const [l, c, h] = coincidencia.slice(1).map(Number)
  return { l, c, h }
}

export function aOklab({ l, c, h }) {
  const rad = (h * Math.PI) / 180
  return [l, c * Math.cos(rad), c * Math.sin(rad)]
}

export function aRgbLineal(color) {
  const [l, a, b] = aOklab(color)
  const lp = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
  const mp = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
  const sp = (l - 0.0894841775 * a - 1.291485548 * b) ** 3
  return [
    4.0767416621 * lp - 3.3077115913 * mp + 0.2309699292 * sp,
    -1.2684380046 * lp + 2.6097574011 * mp - 0.3413193965 * sp,
    -0.0041960863 * lp - 0.7034186147 * mp + 1.707614701 * sp,
  ]
}

export const enGamutSrgb = (color) => aRgbLineal(color).every((v) => v >= -0.0005 && v <= 1.0005)

const acotar = (v) => Math.min(1, Math.max(0, v))

export function luminancia(color) {
  const [r, g, b] = aRgbLineal(color).map(acotar)
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

export function contraste(a, b) {
  const [claro, oscuro] = [luminancia(a), luminancia(b)].sort((x, y) => y - x)
  return (claro + 0.05) / (oscuro + 0.05)
}

export function distancia(a, b) {
  const [l1, a1, b1] = aOklab(a)
  const [l2, a2, b2] = aOklab(b)
  return Math.hypot(l1 - l2, a1 - a2, b1 - b2)
}

export function leerTokens(css) {
  const tokens = {}
  const par = /--([\w-]+):\s*light-dark\(\s*(oklch\([^)]*\))\s*,\s*(oklch\([^)]*\))\s*\)\s*;/g
  for (const [, nombre, claro, oscuro] of css.matchAll(par)) {
    tokens[nombre] = { claro: leerOklch(claro), oscuro: leerOklch(oscuro) }
  }
  for (const [, nombre, valor] of css.matchAll(/--([\w-]+):\s*(oklch\([^)]*\))\s*;/g)) {
    tokens[nombre] = { claro: leerOklch(valor), oscuro: leerOklch(valor) }
  }
  return tokens
}
