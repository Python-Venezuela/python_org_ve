# Python Venezuela 🇻🇪🐍

**Código, comunidad e ideas para construir un futuro con impacto.**

Somos PyVE: una comunidad abierta e inclusiva de personas apasionadas por Python y Venezuela, dentro y fuera del país. Queremos compartir conocimiento, colaborar sin fronteras y convertir ideas en soluciones para necesidades reales. 🚀

🌐 [Visita python.org.ve](https://www.python.org.ve/) · 📰 [Lee el blog](https://www.python.org.ve/blog/) · 𝕏 [Síguenos en @PyVEOficial](https://x.com/PyVEOficial)

## ¿Qué nos mueve? 💡

- **Conectar a la comunidad:** crear una red de colaboración y apoyo mutuo entre Pythonistas venezolanos en todo el mundo.
- **Resolver problemas reales:** impulsar proyectos de automatización, análisis de datos, gestión y tecnología con impacto social.
- **Promover Python en Venezuela:** mostrar su potencial en empresas, instituciones, emprendimientos y proyectos de desarrollo.
- **Construir juntos:** fomentar una comunidad respetuosa, inclusiva y sostenible, hecha por y para sus integrantes.

Conoce más en [Bienvenidos a Python Venezuela](https://www.python.org.ve/blog/bienvenidos-a-python-venezuela/).

## ¡Súmate! 🤝

¿Usas Python en tu trabajo o en tus proyectos? Comparte tu experiencia. ¿Tienes una idea para resolver un problema o fortalecer la comunidad? ¡Queremos conocerla!

1. **¡Agrégate a nuestra lista de contactos!** Suscríbete en [python.org.ve](https://www.python.org.ve/) para recibir anuncios, noticias y oportunidades de participación.
2. **Síguenos en X:** [@PyVEOficial](https://x.com/PyVEOficial).
3. **Conoce la convocatoria para el primer Comité Organizador** en [esta publicación](https://www.python.org.ve/blog/convocatoria-abierta-comit%C3%A9-organizador-de-pyve/). Está dirigida a venezolanos, dondequiera que vivan, con más de cinco años de experiencia en Python o experiencia liderando proyectos donde Python sea la herramienta principal. Consulta allí los detalles para postularte por correo a [admin@python.org.ve](mailto:admin@python.org.ve).

**Contacto principal:** Miguel Sanda · [miguel@python.org.ve](mailto:miguel@python.org.ve)

## Sobre este sitio 🛠️

Este sitio es de código abierto y está construido con Python, Django Web Framework y Wagtail. Es un punto de encuentro pensado para evolucionar junto con la comunidad.

### Despliegue 🚀

El proyecto requiere Python 3.14 o superior y usa [uv](https://docs.astral.sh/uv/) para gestionar sus dependencias. Instálalas con `uv sync --locked` y ejecuta los comandos con `uv run`.

| Servidor | Sin Docker | Para Docker |
| --- | --- | --- |
| Gunicorn | `run_wsgi_server` | `run_wsgi_server_docker` |
| Granian | `run_granian_wsgi_server` | `run_granian_wsgi_server_docker` |

Todos aceptan `--host`, `--port`, `--workers` y `--threads`. Por defecto escuchan en el puerto `8000`, en `127.0.0.1` sin Docker y en `0.0.0.0` con el comando para Docker. El número de procesos se ajusta a las CPU disponibles, con un máximo de dos, y se usan dos hilos por proceso. Por ejemplo:

```bash
uv run run_wsgi_server --host 127.0.0.1 --port 8001 --workers 2 --threads 4
```

Los valores de `--workers` y `--threads` deben ser enteros positivos; ajústalos según la carga y la memoria disponible. En Granian, `--threads` configura los hilos bloqueantes de WSGI.

La imagen Docker inicia Gunicorn en `0.0.0.0:8000`. No ejecuta migraciones ni recopila archivos estáticos al arrancar: realiza estas tareas por separado antes de servir tráfico.

Tanto los servidores como `manage.py` usan la configuración de desarrollo por defecto. Para producción, establece `DJANGO_SETTINGS_MODULE=pyve_web.settings.prod` y configura las variables requeridas para la base de datos, el correo y el almacenamiento antes de ejecutar, por ejemplo, `uv run python manage.py migrate --noinput` y `uv run python manage.py collectstatic --noinput`. Consulta `pyve_web/settings/base.py` y `pyve_web/settings/prod.py` para conocer las variables necesarias.

### Internacionalización 🌍

El español es el idioma predeterminado y utiliza URLs sin prefijo; las páginas en inglés usan `/en/`. Las URLs sin prefijo siempre usan español, independientemente del idioma del navegador o de la cookie de idioma. El selector enlaza a las traducciones publicadas y, si una página no tiene traducción publicada, dirige al inicio del idioma elegido.

Después del despliegue, ejecuta las migraciones de Django y añade el idioma inglés en Wagtail, en **Settings > Locales**. Traduce y publica la página de inicio y sus páginas hijas en Wagtail; mientras tanto, se usará el árbol de páginas predeterminado. Las cadenas de la interfaz se mantienen en `pyve_web/locale` y deben compilarse con `manage.py compilemessages` después de modificar los catálogos.

### SEO 🔎

- En **Settings > Sites**, configura el sitio predeterminado con el dominio público `www.python.org.ve`, el puerto `443` y la página raíz correcta. Wagtail usa esta configuración para las URLs canónicas, las traducciones, el sitemap y el enlace del sitemap en `robots.txt`; comprueba también la configuración de los sitios de otros entornos.
- En la pestaña **Promote** de cada página, escribe un título y una descripción de búsqueda específicos y fieles al contenido, en cada idioma. Los artículos sin descripción usan su extracto; su imagen destacada se usa al compartirlos. Publica las traducciones para que aparezcan como alternativas de idioma.
- Wagtail genera `/sitemap.xml` para páginas públicas y publicadas. Envía esa URL a [Google Search Console](https://search.google.com/search-console/) y revisa la indexación; verifica los datos estructurados con la [prueba de resultados enriquecidos](https://search.google.com/test/rich-results). Los resultados enriquecidos no están garantizados.
- Mide la experiencia real con [Core Web Vitals](https://developers.google.com/search/docs/appearance/core-web-vitals) y mejora el contenido y la accesibilidad de forma continua. Consulta también las guías de Google sobre [SEO](https://developers.google.com/search/docs/fundamentals/seo-starter-guide), [URLs canónicas](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) y [artículos](https://developers.google.com/search/docs/appearance/structured-data/article).

### Autoría de los commits

Cada commit de este repositorio es de Miguel Sanda (`msanda@edmagroup.com`). El mensaje no lleva el trailer `Co-authored-by: Miguel Sanda <masl9@pm.me>` ni una línea que mencione a Cursor.

`scripts/git-hooks/commit-msg` borra esa línea exacta, cualquier otro trailer `Co-authored-by` de `masl9@pm.me`, y cualquier línea que mencione a Cursor. El resto del mensaje se queda. Instálalo en un clon con:

```bash
sh scripts/git-hooks/install.sh
```

Eso copia el script a `.git/hooks/commit-msg`. Esa carpeta no se versiona, y un `core.hooksPath` propio no sirve en un Cloud Agent: Cursor lo sustituye por su dispatcher. El dispatcher ejecuta el hook del repositorio y después vuelve a escribir el trailer (`commit-msg.cursor.co-author`). El hook no puede ganar en esas máquinas.

El control que sí corre es `.github/workflows/commit-attribution.yml`. En cada pull request revisa los commits entre el merge-base con la rama base y la cabeza, y falla si el autor o el committer no es Miguel Sanda, si el mensaje menciona a Cursor o si trae ese trailer. Un merge cuyo mensaje incluye un nombre de rama con `cursor/` también falla.

**¡Construyamos PyVE juntos, sin fronteras!** 💪🐍