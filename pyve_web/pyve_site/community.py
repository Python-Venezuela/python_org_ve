"""Bloques del hub y el orden en que el menú los pide.

Acerca, código de conducta, cómo participar y gobernanza comparten un cuerpo
de título y párrafo. La página de recursos agrupa enlaces. Las páginas en sí
viven en pyve_web.pyve_site.models.hub.

HubHeadingBlock se queda en este módulo. La migración 0006 lo importa como
pyve_web.pyve_site.community.HubHeadingBlock, y esa ruta tiene que seguir
resolviendo.
"""

from django.utils.translation import gettext_lazy as _
from wagtail.blocks import CharBlock, ListBlock, RichTextBlock, StreamBlock, StructBlock, TextBlock, URLBlock
from wagtail.models import Page

RICH_TEXT_FEATURES: list[str] = ['h3', 'h4', 'bold', 'italic', 'link', 'ol', 'ul', 'hr']


class HubHeadingBlock(CharBlock):
    """Un título de sección, pintado como encabezado de verdad y no como texto suelto."""

    class Meta:
        """Plantilla y nombre del título del hub en el editor."""

        template = 'pyve_site/blocks/hub_heading.html'
        icon = 'title'
        label = _('Título')


class CommunityStreamBlock(StreamBlock):
    """Títulos y texto enriquecido para las páginas simples de la comunidad."""

    heading = HubHeadingBlock()
    paragraph = RichTextBlock(features=RICH_TEXT_FEATURES, label=_('Párrafo'))

    class Meta:
        """Nombre del stream compartido de la comunidad en el editor."""

        label = _('Contenido')


class ResourceLinkBlock(StructBlock):
    """Un enlace para aprender: título, URL y una nota opcional."""

    title = CharBlock(label=_('Título'))
    url = URLBlock(label=_('Enlace'))
    description = TextBlock(required=False, label=_('Descripción'))

    class Meta:
        """Nombre de un enlace de recurso en el editor."""

        icon = 'link'
        label = _('Enlace')


class ResourceCategoryBlock(StructBlock):
    """Un grupo de enlaces relacionados, como tutoriales o páginas de la región."""

    heading = CharBlock(label=_('Categoría'))
    introduction = TextBlock(required=False, label=_('Introducción'))
    links = ListBlock(ResourceLinkBlock(), label=_('Enlaces'))

    class Meta:
        """Plantilla y nombre de una categoría de recursos en el editor."""

        template = 'pyve_site/blocks/resource_category.html'
        icon = 'list-ul'
        label = _('Categoría de recursos')


class ResourceStreamBlock(StreamBlock):
    """El cuerpo de la página de recursos: categorías, cada una con sus enlaces."""

    category = ResourceCategoryBlock()

    class Meta:
        """Nombre del stream de recursos en el editor."""

        label = _('Recursos')


class ShownInMenusMixin:
    """Estas páginas nacen marcadas para el menú automático de Wagtail.

    El editor puede quitarlas después, desde «Mostrar en menús», sin tocar el título.
    """

    show_in_menus_default = True


class CommunityNavigation:
    """Elige las páginas del hub que van junto a Inicio y Blog."""

    # models.hub llena esta tupla cuando carga las páginas del hub.
    PAGE_MODELS: tuple[type[Page], ...] = ()

    @classmethod
    def pages_under(cls, home: Page) -> list[Page]:
        """Devuelve las páginas vivas del hub bajo esta portada, en el orden del menú."""
        children = home.get_children().live().public().specific()
        by_model: dict[type[Page], Page] = {}
        for child in children:
            by_model[child.__class__] = child
        ordered: list[Page] = []
        for model in cls.PAGE_MODELS:
            match = by_model.get(model)
            if match is not None:
                ordered.append(match)
        return ordered
