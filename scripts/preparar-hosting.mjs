import { spawnSync } from 'node:child_process'
import { cpSync, existsSync, rmSync } from 'node:fs'
import { join } from 'node:path'

const raiz = join(import.meta.dirname, '..')

function ejecutar(carpeta, ...argumentos) {
  const comando = `npm ${argumentos.join(' ')}`
  const resultado = spawnSync(comando, { cwd: join(raiz, carpeta), stdio: 'inherit', shell: true })
  if (resultado.status !== 0) {
    console.error(`Falló "${comando}" en ${carpeta}.`)
    process.exit(resultado.status ?? 1)
  }
}

for (const carpeta of ['frontend-next', 'presentacion']) {
  if (!existsSync(join(raiz, carpeta, 'node_modules'))) ejecutar(carpeta, 'ci')
  ejecutar(carpeta, 'run', 'build')
}

const destino = join(raiz, 'frontend-next', 'dist', 'presentacion')
rmSync(destino, { recursive: true, force: true })
cpSync(join(raiz, 'presentacion', 'dist'), destino, { recursive: true })
console.log('Hosting listo: frontend-next/dist con la presentación en /presentacion/.')
