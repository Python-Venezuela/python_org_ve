// Builds the public stylesheet and the small site script.
// Files land in the Django static tree and are served under /static/pyve_web/bundle/.
// PostCSS (tailwind.config.js plus the token file) produces the CSS. There is no
// Tailwind plugin here: Vite picks up postcss.config.js on its own.
import { defineConfig } from 'vite'

export default defineConfig({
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
        // Compiled script and stylesheet keep these names on every build.
        // Leave the CSS as its own file, and do not emit import or export.
        // skeleton.html loads the script with defer. On the deployed site that
        // file comes from another host with no CORS header, so a module would not run.
        entryFileNames: 'assets/pyve.js',
        chunkFileNames: 'assets/pyve.js',
        assetFileNames: 'assets/pyve[extname]',
      },
    },
  },
})
