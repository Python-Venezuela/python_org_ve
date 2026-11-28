"""Bloques de StreamField que un editor puede apilar en la portada de Python Venezuela.

Cada bloque es una sección: un hero, una fila de ideas, un llamado, prosa
o una hilera corta de cifras. Si el stream queda vacío, la portada usa el
diseño que ya viene armado.
"""

from django.utils.translation import gettext_lazy as _
from wagtail.blocks import CharBlock, ListBlock, RichTextBlock, StreamBlock, StructBlock, TextBlock

RICH_TEXT_FEATURES: tuple[str, ...] = (
    'h2',
    'h3',
    'h4',
    'bold',
    'italic',
    'link',
    'ol',
    'ul',
    'hr',
    'blockquote',
    'superscript',
    'subscript',
    'strikethrough',
    'code',
)

class LinkBlock(StructBlock):
    """Una etiqueta y una URL: ruta del sitio o ancla dentro de la página."""

    label = CharBlock(label=_('Etiqueta'), max_length=80)
    url = CharBlock(
        label=_('Enlace'),
        max_length=300,
        help_text=_('Ruta (/blog/), ancla (#participar) o dirección completa.'),
    )

    class Meta:
        """Cómo se llama el enlace dentro del editor."""

        icon = 'link'
        label = _('Enlace')


class HeroBlock(StructBlock):
    """La sección de apertura: un título, un texto corto y los enlaces."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160)
    text = TextBlock(label=_('Texto'), required=False)
    links = ListBlock(LinkBlock(), label=_('Enlaces'), required=False)
    anchor = CharBlock(
        label=_('Ancla'),
        max_length=80,
        required=False,
        help_text=_('Opcional. Sin el símbolo #. Se guarda en minúsculas y guiones.'),
    )

    class Meta:
        """Plantilla y nombre del hero en el selector."""

        icon = 'home'
        label = _('Hero')
        group = _('Portada')
        template = 'pyve_site/blocks/hero_block.html'


class FeatureItemBlock(StructBlock):
    """Una tarjeta de la grilla de ideas."""

    title = CharBlock(label=_('Título'), max_length=80)
    text = TextBlock(label=_('Texto'))
    href = CharBlock(label=_('Enlace'), max_length=300, required=False)
    href_label = CharBlock(label=_('Etiqueta del enlace'), max_length=80, required=False)

    class Meta:
        """Nombre de una sola tarjeta en el selector."""

        icon = 'doc-empty'
        label = _('Idea')


class FeatureGridBlock(StructBlock):
    """Un título y una fila de tarjetas cortas."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160)
    intro = TextBlock(label=_('Introducción'), required=False)
    features = ListBlock(FeatureItemBlock(), label=_('Ideas'))
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Plantilla y nombre de la grilla en el selector."""

        icon = 'grip'
        label = _('Rejilla')
        group = _('Portada')
        template = 'pyve_site/blocks/feature_grid_block.html'


class CallToActionBlock(StructBlock):
    """Una invitación corta, con un solo botón."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160)
    text = TextBlock(label=_('Texto'), required=False)
    button_label = CharBlock(label=_('Botón'), max_length=80)
    button_url = CharBlock(label=_('Destino del botón'), max_length=300)
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Plantilla y nombre del llamado en el selector."""

        icon = 'pick'
        label = _('Llamado')
        group = _('Portada')
        template = 'pyve_site/blocks/call_to_action_block.html'


class RichTextSectionBlock(StructBlock):
    """Una sección de prosa, con título opcional."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160, required=False)
    body = RichTextBlock(label=_('Texto'), features=list(RICH_TEXT_FEATURES))
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Plantilla y nombre del texto enriquecido en el selector."""

        icon = 'doc-full'
        label = _('Texto')
        group = _('Portada')
        template = 'pyve_site/blocks/rich_text_block.html'


class StatItemBlock(StructBlock):
    """Una cifra o una palabra corta, con su etiqueta debajo."""

    value = CharBlock(label=_('Valor'), max_length=40)
    label = CharBlock(label=_('Etiqueta'), max_length=120)
    detail = CharBlock(label=_('Detalle'), max_length=160, required=False)

    class Meta:
        """Nombre de una sola cifra en el selector."""

        icon = 'list-ol'
        label = _('Cifra')


class StatsCalloutBlock(StructBlock):
    """Una nota destacada, con una fila de cifras o palabras cortas."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160, required=False)
    text = TextBlock(label=_('Texto'), required=False)
    stats = ListBlock(StatItemBlock(), label=_('Cifras'), required=False)
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Plantilla y nombre de las cifras en el selector."""

        icon = 'warning'
        label = _('Cifras y nota')
        group = _('Portada')
        template = 'pyve_site/blocks/stats_callout_block.html'


class HomePageStreamBlock(StreamBlock):
    """Las secciones que un editor puede poner en la portada, en el orden que quiera."""

    hero = HeroBlock()
    feature_grid = FeatureGridBlock()
    call_to_action = CallToActionBlock()
    rich_text = RichTextSectionBlock()
    stats_callout = StatsCalloutBlock()

    class Meta:
        """Nombre del stream de la portada en el selector."""

        label = _('Secciones de la portada')
