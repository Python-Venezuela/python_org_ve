// Builds the public stylesheet and the small site script.
// Files land in the Django static tree and are served under /static/pyve_web/bundle/.
// The dev server uses that same prefix so django-vite can point at it.
import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [tailwindcss()],
  base: '/static/pyve_web/bundle/',
  server: {
    host: 'localhost',
    port: 5173,
    strictPort: true,
    origin: 'http://localhost:5173',
    cors: true,
  },
  build: {
    manifest: 'manifest.json',
    outDir: '../pyve_web/static/pyve_web/bundle',
    emptyOutDir: true,
    rollupOptions: {
      input: 'src/main.js',
      output: {
        // Compiled script and stylesheet are pyve-<hash>, not the source filename.
        entryFileNames: 'assets/pyve-[hash].js',
        chunkFileNames: 'assets/pyve-[hash].js',
        assetFileNames: 'assets/pyve-[hash][extname]',
      },
    },
  },
})
