"""Prints the compiled pyve_styles files into the public page."""

import json
from pathlib import Path

from django import template
from django.conf import settings
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

ENTRY_NAME = 'src/main.js'


class CompiledStyles:
    """Turns the Vite manifest into stylesheet and script tags."""

    def __init__(self, manifest_path: Path, static_prefix: str) -> None:
        """Stores where yarn build wrote the manifest and how Django serves it."""
        self.manifest_path = manifest_path
        self.static_prefix = static_prefix

    def tags(self) -> str:
        """Returns one link tag per stylesheet and one module script for the site."""
        entry = self.entry()
        pieces = [self.stylesheet(name=name) for name in entry.get('css', [])]
        pieces.append(self.script(name=entry['file']))
        return mark_safe('\n'.join(pieces))

    def entry(self) -> dict:
        """Reads the current manifest so a new build is picked up on the next request."""
        text = self.manifest_path.read_text(encoding='utf-8')
        return json.loads(text)[ENTRY_NAME]

    def stylesheet(self, name: str) -> str:
        """Links one compiled stylesheet."""
        return format_html('<link rel="stylesheet" href="{}">', self.url(name=name))

    def script(self, name: str) -> str:
        """Loads the compiled site script as a module."""
        return format_html('<script type="module" src="{}"></script>', self.url(name=name))

    def url(self, name: str) -> str:
        """Resolves a manifest path through Django static files."""
        return static(f'{self.static_prefix}/{name}')


@register.simple_tag
def pyve_styles() -> str:
    """Includes the compiled pyve_styles CSS and JS in the page."""
    return CompiledStyles(
        manifest_path=Path(settings.VITE_MANIFEST_PATH),
        static_prefix=settings.VITE_STATIC_PREFIX,
    ).tags()
