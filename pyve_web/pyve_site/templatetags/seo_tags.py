"""Template tag that prints the public page metadata."""

from django import template

from pyve_web.pyve_site.core.seo import PageSEO

register = template.Library()


@register.simple_tag(takes_context=True)
def page_seo(context, page) -> dict:
    """Prepares the metadata the page template prints in the head."""
    return PageSEO.metadata(page=page, request=context.get('request'))
