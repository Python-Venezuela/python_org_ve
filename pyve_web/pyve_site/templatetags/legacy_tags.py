"""Filtro para que los sitios que Legado nombra en el texto sean enlaces."""

from django import template
from django.utils.html import conditional_escape
from django.utils.safestring import SafeString, mark_safe

from pyve_web.pyve_site.legacy_content import LegacyCatalog

register = template.Library()


@register.filter(name='enlazar_sitios')
def enlazar_sitios(value: object) -> str:
    """Devuelve el texto con enlace en los sitios y correos que ya estaban escritos."""
    if isinstance(value, SafeString):
        html = str(value)
    else:
        html = str(conditional_escape(value))
    return mark_safe(LegacyCatalog.link_known_sites(text=html))
