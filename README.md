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

Para desplegar sin Docker, ejecuta `run_wsgi_server`: Gunicorn escucha en `127.0.0.1:8054`, adecuado para un proxy inverso local. En Docker, `run_wsgi_server_docker` escucha en `0.0.0.0:8054` para permitir el acceso al contenedor.

### Internacionalización 🌍

El español es el idioma predeterminado y utiliza URLs sin prefijo; las páginas en inglés usan `/en/`. Las URLs sin prefijo siempre usan español, independientemente del idioma del navegador o de la cookie de idioma. El selector enlaza a las traducciones publicadas y, si una página no tiene traducción publicada, dirige al inicio del idioma elegido.

Después del despliegue, ejecuta las migraciones de Django y añade el idioma inglés en Wagtail, en **Settings > Locales**. Traduce y publica la página de inicio y sus páginas hijas en Wagtail; mientras tanto, se usará el árbol de páginas predeterminado. Las cadenas de la interfaz se mantienen en `pyve_web/locale` y deben compilarse con `manage.py compilemessages` después de modificar los catálogos.

**¡Construyamos PyVE juntos, sin fronteras!** 💪🐍