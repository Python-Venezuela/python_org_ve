"""Etiquetas de plantilla del menú público."""

from django import template
from django.template import Context

from pyve_web.pyve_site.core.navigation import SiteMenu, SiteNavigation
from pyve_web.pyve_site.core.translations import PageTranslations

register = template.Library()


@register.simple_tag(takes_context=True)
def site_menu(context: Context) -> SiteMenu:
    """Devuelve Inicio, Blog y Comunidad para el encabezado y el pie."""
    return SiteNavigation.menu(request=context.get('request'))


@register.simple_tag(takes_context=True)
def blog_href(context: Context) -> str:
    """Devuelve la URL del blog en el idioma activo."""
    return SiteNavigation.menu(request=context.get('request')).blog_url


@register.simple_tag(takes_context=True)
def legacy_href(context: Context) -> str:
    """Devuelve la URL de Legado en el idioma activo, o /legado/ si la página aún no está."""
    return SiteNavigation.menu(request=context.get('request')).legacy_url


@register.simple_tag(takes_context=True)
def join_list_href(context: Context) -> str:
    """Devuelve la URL de la página para apuntarse a la lista."""
    return SiteNavigation.menu(request=context.get('request')).join_url


@register.simple_tag(takes_context=True)
def translation_target(context: Context, language_code: str) -> str:
    """La ruta a la que salta el selector cuando la persona cambia de idioma."""
    return PageTranslations.path_for(
        page=context.get('page'),
        request=context.get('request'),
        language_code=language_code,
    )
