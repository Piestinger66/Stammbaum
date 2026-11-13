import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [svelte()],
  server: {
    port: 5173,
    // Im Entwicklungsmodus leitet Vite /api an das Backend weiter.
    // changeOrigin setzt den Host-Header auf 127.0.0.1:8000 (Backend prüft den Host).
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      // Programmsymbol liefert das Backend (eine Quelle: backend/stammbaum/assets).
      '/favicon.ico': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
  build: {
    // ELK.js (~1,5 MB) wird bei Bedarf als eigene Datei nachgeladen; für eine lokale
    // App ist das unkritisch – die Standardwarnung ab 500 kB entfällt daher.
    chunkSizeWarningLimit: 1600,
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
