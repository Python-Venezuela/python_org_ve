"""Etiquetas chiquitas del sitio, como la versión que sale en el pie."""

from importlib.metadata import PackageNotFoundError, version

from django import template

register = template.Library()


@register.simple_tag
def app_version():
    """Obtiene la versión instalada de la aplicación, si está disponible."""
    try:
        return version('python-venezuela')
    except PackageNotFoundError:
        return ''