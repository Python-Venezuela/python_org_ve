// Builds the public stylesheet and the small site script.
// Files land in dist/ and Django serves them under /static/pyve_styles/.
// The dev server uses that same prefix so django-vite can point at it.
import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [tailwindcss()],
  base: '/static/pyve_styles/',
  server: {
    host: 'localhost',
    port: 5173,
    strictPort: true,
    origin: 'http://localhost:5173',
    cors: true,
  },
  build: {
    manifest: 'manifest.json',
    outDir: 'dist',
    emptyOutDir: true,
    rollupOptions: {
      input: 'src/main.js',
    },
  },
})
