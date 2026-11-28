# pyve-styles

Public CSS and the small site script for python.org.ve. Tailwind 4 runs through Vite, and the packages are installed with Yarn 4. Django serves the compiled `assets/pyve.css` and `assets/pyve.js`. `skeleton.html` includes them with `{% pyve_styles %}`.

## Watch while developing

```bash
cd pyve_styles
corepack enable
yarn install --immutable
yarn build --watch
```

Each rebuild updates `pyve_web/static/pyve_web/bundle/`. The next Django request reads that manifest and links the new files.

## Production build

```bash
cd pyve_styles
corepack enable
yarn install --immutable
yarn build
```

That writes `pyve_web/static/pyve_web/bundle/`, including `manifest.json`, `assets/pyve.css`, and `assets/pyve.js`. `collectstatic` copies that folder because it already lives under `pyve_web/static`. The Docker image runs this build in a Node stage and copies the bundle into the Python image. Node is not installed in the runtime image.

The package manager is Yarn 4.19.0. `package.json` pins that version, and `.yarn/releases/yarn-4.19.0.cjs` is the binary the install and the Docker build both run. `yarn preview` serves the built files locally if you want to look at them without Django.
