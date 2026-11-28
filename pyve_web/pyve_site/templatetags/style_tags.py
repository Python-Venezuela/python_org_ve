"""Links the compiled public stylesheet and script."""

from django import template
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

STYLESHEET = 'pyve_web/bundle/assets/pyve.css'
SCRIPT = 'pyve_web/bundle/assets/pyve.js'


@register.simple_tag
def pyve_styles() -> str:
    """Returns the link and script tags for the compiled site files."""
    stylesheet = format_html('<link rel="stylesheet" href="{}">', static(STYLESHEET))
    script = format_html('<script type="module" src="{}"></script>', static(SCRIPT))
    return mark_safe('\n'.join((stylesheet, script)))
