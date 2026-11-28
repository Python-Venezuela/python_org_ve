# pyve-styles

Public CSS and the small site script for python.org.ve. Tailwind 4 runs through Vite, and the packages are installed with Yarn 4. Django reads the built files with django-vite.

## Watch while developing

In one terminal:

```bash
cd pyve_styles
corepack enable
yarn install --immutable
yarn dev
```

In another, with the Vite dev server turned on for Django:

```bash
DJANGO_VITE_DEV_MODE=true uv run python manage.py runserver
```

The dev server listens on `http://localhost:5173` and uses the same `/static/pyve_web/bundle/` prefix as production.

## Production build

```bash
cd pyve_styles
corepack enable
yarn install --immutable
yarn build
```

That writes `pyve_web/static/pyve_web/bundle/`, including `manifest.json` and the hashed CSS and JS. `collectstatic` copies that folder because it already lives under `pyve_web/static`. The Docker image runs this build in a Node stage and copies the bundle into the Python image. Node is not installed in the runtime image.

The package manager is Yarn 4.19.0. `package.json` pins that version, and `.yarn/releases/yarn-4.19.0.cjs` is the binary the install and the Docker build both run. `yarn preview` serves the built files locally if you want to look at them without Django.
