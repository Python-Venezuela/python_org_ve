# pyve-styles

Public CSS and the small site script for python.org.ve. Tailwind 4 runs through Vite. Django reads the built files with django-vite.

## Watch while developing

In one terminal:

```bash
cd pyve_styles
npm ci
npm run dev
```

In another, with the Vite dev server turned on for Django:

```bash
DJANGO_VITE_DEV_MODE=true uv run python manage.py runserver
```

The dev server listens on `http://localhost:5173` and uses the same `/static/pyve_styles/` prefix as production.

## Production build

```bash
cd pyve_styles
npm ci
npm run build
```

That writes `pyve_styles/dist/`, including `manifest.json` and the hashed CSS and JS. `collectstatic` copies that folder. The Docker image runs this build in a Node stage and copies `dist/` into the Python image. Node is not installed in the runtime image.

`npm run preview` serves the built files locally if you want to look at them without Django.
