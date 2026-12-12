import { fileURLToPath } from 'node:url'
import babel from '@rolldown/plugin-babel'
import react, { reactCompilerPreset } from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'

const carpeta = fileURLToPath(new URL('.', import.meta.url))

export default defineConfig(({ mode }) => {
  const entorno = loadEnv(mode, carpeta, 'GEMMYPE_')
  const puerto = Number(entorno.GEMMYPE_API_PORT)
  const puertoLocal = Number.isInteger(puerto) && puerto >= 1024 && puerto <= 65535 ? puerto : 8000

  return {
    plugins: [react(), babel({ presets: [reactCompilerPreset()] })],
    server: {
      proxy: {
        '/api': {
          target: `http://127.0.0.1:${puertoLocal}`,
          changeOrigin: true,
        },
      },
    },
    test: {
      environment: 'jsdom',
      testTimeout: 15000,
      setupFiles: ['./src/test-setup.js'],
    },
  }
})
