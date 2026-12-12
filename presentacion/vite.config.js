import { readFile } from 'node:fs/promises';
import { defineConfig } from 'vite';
import tailwindcss from '@tailwindcss/vite';

const report = new URL('./informe-mypes-peru.md', import.meta.url);

export default defineConfig({
  base: './',
  plugins: [
    tailwindcss(),
    {
      name: 'include-gemmype-report',
      async generateBundle() {
        this.emitFile({
          type: 'asset',
          fileName: 'informe-mypes-peru.md',
          source: await readFile(report),
        });
      },
    },
  ],
});
