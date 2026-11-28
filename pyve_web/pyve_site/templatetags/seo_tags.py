"""Etiqueta de plantilla que arma los metadatos de la página pública."""

from django import template

from pyve_web.pyve_site.core.seo import PageSEO

register = template.Library()


@register.simple_tag(takes_context=True)
def page_seo(context, page) -> dict:
    """Prepara los metadatos que la plantilla pinta en el head."""
    return PageSEO.metadata(page=page, request=context.get('request'))
