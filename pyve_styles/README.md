# pyve-styles

Public CSS and the small site script for python.org.ve. Tailwind 3 runs through PostCSS and Vite, and the packages are installed with Yarn 4. Colors come from `tailwind.config.js` and `src/tailwind.custom.css`. Django serves the compiled `assets/pyve.css` and `assets/pyve.js`. `skeleton.html` includes them with the `static` template tag.

Dark mode is the `dark` class on `<html>`. The token file overrides the channels on `:root.dark`. A short script in `skeleton.html` sets that class before paint, using the saved choice or the operating system setting. The header button writes the choice to `localStorage` under `pyve-theme`.

## Watch while developing

```bash
cd pyve_styles
corepack enable
yarn install --immutable
yarn build --watch
```

Each rebuild updates `pyve_web/static/pyve_web/bundle/assets/pyve.css` and `assets/pyve.js`. Django links those two files.

## Production build

```bash
cd pyve_styles
corepack enable
yarn install --immutable
yarn build
```

That writes `pyve_web/static/pyve_web/bundle/assets/pyve.css` and `assets/pyve.js`. Commit that folder. `collectstatic` copies it because it already lives under `pyve_web/static`, and the Docker image copies the committed files. The image does not run Node.

The package manager is Yarn 4.19.0, pinned by `packageManager` in `package.json`. Corepack installs that version for local work. `yarn preview` serves the built files locally if you want to look at them without Django.
