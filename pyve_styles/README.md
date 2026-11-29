# pyve-styles

Public CSS and the small site script for python.org.ve. Tailwind 4 runs through Vite, and the packages are installed with Yarn 4. Django serves the compiled `assets/pyve.css` and `assets/pyve.js`. `skeleton.html` includes them with the `static` template tag.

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
