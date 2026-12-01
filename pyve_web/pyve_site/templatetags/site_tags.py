"""Etiquetas chiquitas del sitio, como la versión que sale en el pie."""

from importlib.metadata import PackageNotFoundError, version

from django import template

from pyve_web.pyve_site.core.links import WHATSAPP_GROUP_URL

register = template.Library()


@register.simple_tag
def app_version():
    """Obtiene la versión instalada de la aplicación, si está disponible."""
    try:
        return version('python-venezuela')
    except PackageNotFoundError:
        return ''


@register.simple_tag
def whatsapp_group_url():
    """Return the community WhatsApp group link."""
    return WHATSAPP_GROUP_URL