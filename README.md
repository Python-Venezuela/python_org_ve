# Python Venezuela 🇻🇪🐍

**Código, comunidad e ideas para construir un futuro con impacto.**

Somos PyVE: una comunidad abierta e inclusiva de personas apasionadas por Python y Venezuela, dentro y fuera del país. Queremos compartir conocimiento, colaborar sin fronteras y convertir ideas en soluciones para necesidades reales. 🚀

🌐 [Visita python.org.ve](https://www.python.org.ve/) · 📰 [Lee el blog](https://www.python.org.ve/blog/) · 𝕏 [Síguenos en @PyVEOficial](https://x.com/PyVEOficial)

## Únete a la comunidad

En el grupo se conversa. Por la lista te llegan los avisos.

1. **Entra al grupo de WhatsApp** de Python Venezuela: [únete aquí](https://chat.whatsapp.com/CI73RpI4SOO0NoPU5jjXZN).
2. **Apúntate a la lista de correo** en [python.org.ve/unirse](https://www.python.org.ve/unirse/).

## ¿Qué nos mueve? 💡

- **Conectar a la comunidad:** crear una red de colaboración y apoyo mutuo entre Pythonistas venezolanos en todo el mundo.
- **Resolver problemas reales:** impulsar proyectos de automatización, análisis de datos, gestión y tecnología con impacto social.
- **Promover Python en Venezuela:** mostrar su potencial en empresas, instituciones, emprendimientos y proyectos de desarrollo.
- **Construir juntos:** fomentar una comunidad respetuosa, inclusiva y sostenible, hecha por y para sus integrantes.

Conoce más en [Bienvenidos a Python Venezuela](https://www.python.org.ve/blog/bienvenidos-a-python-venezuela/).

## ¡Súmate! 🤝

¿Usas Python en tu trabajo o en tus proyectos? Comparte tu experiencia. ¿Tienes una idea para resolver un problema o fortalecer la comunidad? ¡Queremos conocerla! Cuéntala en el grupo.

**Convocatoria para el primer Comité Organizador.** Los detalles están en [esta publicación](https://www.python.org.ve/blog/convocatoria-abierta-comit%C3%A9-organizador-de-pyve/). Va dirigida a venezolanos, dondequiera que vivan, con más de cinco años de experiencia en Python o experiencia liderando proyectos donde Python sea la herramienta principal. Para postularte, escribe a [admin@python.org.ve](mailto:admin@python.org.ve).

**Contacto principal:** Miguel Sanda · [miguel@python.org.ve](mailto:miguel@python.org.ve)

## Sobre este sitio 🛠️

Este sitio es de código abierto y está construido con Python, Django Web Framework y Wagtail. Es un punto de encuentro pensado para evolucionar junto con la comunidad.

### Despliegue 🚀

El proyecto requiere Python 3.14 o superior y usa [uv](https://docs.astral.sh/uv/) para gestionar sus dependencias. Instálalas con `uv sync --locked` y ejecuta los comandos con `uv run`.

| Servidor | Sin Docker | Para Docker |
| --- | --- | --- |
| Gunicorn | `run_wsgi_server` | `run_wsgi_server_docker` |
| Granian | `run_granian_wsgi_server` | `run_granian_wsgi_server_docker` |

Todos aceptan `--host`, `--port`, `--workers` y `--threads`. Por defecto escuchan en el puerto `8000`, en `127.0.0.1` sin Docker y en `0.0.0.0` con el comando para Docker. Si existe la variable `CICD_PORT`, ese es el puerto. `CICD_WEB_WORKERS` y `CICD_WEB_THREADS` cambian el número de procesos e hilos; si no están definidas, el número de procesos se ajusta a las CPU disponibles, con un máximo de dos, y se usan dos hilos por proceso. Por ejemplo:

```bash
uv run run_wsgi_server --host 127.0.0.1 --port 8001 --workers 2 --threads 4
```

Los valores de `--workers` y `--threads` deben ser enteros positivos; ajústalos según la carga y la memoria disponible. En Granian, `--threads` configura los hilos bloqueantes de WSGI.

La imagen Docker inicia Granian en `0.0.0.0` y en el puerto de `CICD_PORT` (8000 si no está definida). Es una sola imagen para los dos despliegues y un solo comando, `run_granian_wsgi_server_docker`. No trae `DJANGO_SETTINGS_MODULE` adentro: lo pone el archivo de Fly de cada app. `fly.dev.toml` es desarrollo (`pyve_web.settings.dev`) y `fly.prod.toml` es producción (`pyve_web.settings.prod`). Los dos se despliegan con `--config`. No hay un `fly.toml` por defecto. El mismo valor lo ven Granian, `run_release` y `manage.py`. Si la variable no está, `manage.py` y `wsgi.py` usan dev. El sitio de desarrollo pide contraseña HTTP cuando existen `DEV_BASIC_AUTH_USER` y `DEV_BASIC_AUTH_PASSWORD`. La producción no. No ejecuta migraciones ni recopila archivos estáticos al construir la imagen ni al arrancar el proceso: GitHub Actions corre `uv run run_release` antes de `fly deploy`, con los secretos de la base de datos y de DigitalOcean Spaces del entorno `development` o `production`. El CSS y el JS compilados entran con el resto del código, desde `pyve_web/static/pyve_web/bundle`. La imagen no corre Node. El staging en Fly.io está descrito en `docs/deploy-flyio.md`.

### Estilos

El CSS y el script del sitio se compilan a `pyve_web/static/pyve_web/bundle/assets/pyve.css` y `assets/pyve.js`. Django solo sirve esos archivos. `skeleton.html` los incluye. Los colores viven en `pyve_styles/tailwind.config.js` y `pyve_styles/src/tailwind.custom.css`. El modo oscuro es la clase `dark` en `<html>`: un script del encabezado la pone antes de pintar, según lo guardado o según el sistema.

Para recompilar mientras trabajas:

```bash
cd pyve_styles && corepack enable && yarn install --immutable && yarn build --watch
```

Django sigue enlazando esos mismos dos archivos. Antes de las pruebas o de `collectstatic`, genera los archivos:

```bash
cd pyve_styles && corepack enable && yarn install --immutable && yarn build
```

Eso escribe `pyve_web/static/pyve_web/bundle/assets/pyve.css` y `assets/pyve.js`. Esos archivos van en el repositorio, y la imagen Docker los copia tal cual. Newsreader, Source Sans 3 y JetBrains Mono llegan desde Google Fonts. `fonts.bunny.net` es un reemplazo directo del host si se prefiere.

Tanto los servidores como `manage.py` usan la configuración de desarrollo por defecto. Para producción, establece `DJANGO_SETTINGS_MODULE=pyve_web.settings.prod` y configura las variables requeridas para la base de datos, el correo y el almacenamiento antes de ejecutar, por ejemplo, `uv run python manage.py migrate --noinput` y `uv run python manage.py collectstatic --noinput`. Consulta `pyve_web/settings/base.py` y `pyve_web/settings/prod.py` para conocer las variables necesarias.

### Internacionalización 🌍

El español es el idioma predeterminado y utiliza URLs sin prefijo; las páginas en inglés usan `/en/`. Las URLs sin prefijo siempre usan español, independientemente del idioma del navegador o de la cookie de idioma. El selector enlaza a las traducciones publicadas y, si una página no tiene traducción publicada, dirige al inicio del idioma elegido.

Después del despliegue, ejecuta las migraciones de Django y añade el idioma inglés en Wagtail, en **Settings > Locales**. Traduce y publica la página de inicio y sus páginas hijas en Wagtail; mientras tanto, se usará el árbol de páginas predeterminado. Las cadenas de la interfaz se mantienen en `pyve_web/locale` y deben compilarse con `manage.py compilemessages` después de modificar los catálogos.

### SEO 🔎

- En **Settings > Sites**, configura el sitio predeterminado con el dominio público `www.python.org.ve`, el puerto `443` y la página raíz correcta. Wagtail usa esta configuración para las URLs canónicas, las traducciones, el sitemap y el enlace del sitemap en `robots.txt`; comprueba también la configuración de los sitios de otros entornos.
- En la pestaña **Promote** de cada página, escribe un título y una descripción de búsqueda específicos y fieles al contenido, en cada idioma. Los artículos sin descripción usan su extracto; su imagen destacada se usa al compartirlos. Publica las traducciones para que aparezcan como alternativas de idioma.
- Wagtail genera `/sitemap.xml` para páginas públicas y publicadas. Envía esa URL a [Google Search Console](https://search.google.com/search-console/) y revisa la indexación; verifica los datos estructurados con la [prueba de resultados enriquecidos](https://search.google.com/test/rich-results). Los resultados enriquecidos no están garantizados.
- Mide la experiencia real con [Core Web Vitals](https://developers.google.com/search/docs/appearance/core-web-vitals) y mejora el contenido y la accesibilidad de forma continua. Consulta también las guías de Google sobre [SEO](https://developers.google.com/search/docs/fundamentals/seo-starter-guide), [URLs canónicas](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) y [artículos](https://developers.google.com/search/docs/appearance/structured-data/article).

**¡Construyamos PyVE juntos, sin fronteras!** 💪🐍