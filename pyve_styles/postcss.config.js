import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import autoprefixer from 'autoprefixer'
import postcssImport from 'postcss-import'
import tailwindcss from 'tailwindcss'

const here = dirname(fileURLToPath(import.meta.url))

// Vite runs PostCSS on the stylesheet. Import runs first so the token file
// is in the bundle, then Tailwind turns the config colors into utilities.
export default {
  plugins: [
    postcssImport(),
    tailwindcss({ config: resolve(here, 'tailwind.config.js') }),
    autoprefixer(),
  ],
}
