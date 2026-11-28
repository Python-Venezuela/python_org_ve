"""Etiquetas de plantilla del menú público."""

from django import template
from django.template import Context

from pyve_web.pyve_site.core.navigation import NavigationLink, SiteNavigation

register = template.Library()


@register.simple_tag(takes_context=True)
def navigation_hub(context: Context) -> list[NavigationLink]:
    """Devuelve los espacios del hub para el encabezado y el pie."""
    return SiteNavigation.hub_links(request=context.get('request'))


@register.simple_tag(takes_context=True)
def blog_href(context: Context) -> str:
    """Devuelve la URL del blog en el idioma activo."""
    return SiteNavigation.blog_url(request=context.get('request'))
