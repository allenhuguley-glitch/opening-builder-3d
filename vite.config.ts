import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

// `npm run build:web` makes one self-contained HTML file that runs offline in any browser.
export default defineConfig(({ mode }) => ({
  clearScreen: false,
  server: { port: 1420, strictPort: true },
  plugins: mode === 'single' ? [viteSingleFile()] : [],
  build: { target: 'es2022', outDir: mode === 'single' ? 'dist-web' : 'dist', chunkSizeWarningLimit: 4000, assetsInlineLimit: mode === 'single' ? 100_000_000 : 4096 },
}));
