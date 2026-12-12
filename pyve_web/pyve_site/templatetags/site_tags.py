"""Etiquetas chiquitas del sitio, como la versión que sale en el pie."""

from importlib.metadata import PackageNotFoundError, version

from django import template
from django.conf import settings

from pyve_web.pyve_site.hub_content import HubContent

register = template.Library()


@register.simple_tag
def app_version() -> str:
    """Obtiene la versión instalada de la aplicación, si está disponible."""
    try:
        return version('python-venezuela')
    except PackageNotFoundError:
        return ''


@register.simple_tag
def whatsapp_group_url() -> str:
    """Devuelve la invitación al grupo de WhatsApp, o vacío si no hay."""
    return str(settings.WHATSAPP_GROUP_URL or '').strip()


@register.simple_tag
def telegram_group_url() -> str:
    """Devuelve la invitación al grupo de Telegram, o vacío si no hay."""
    return str(settings.TELEGRAM_GROUP_URL or '').strip()


@register.simple_tag
def repository_url() -> str:
    """Devuelve el repositorio de este sitio en GitHub, el de Python-Venezuela."""
    return HubContent.REPOSITORY_URL
