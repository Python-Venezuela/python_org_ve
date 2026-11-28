"""StreamField blocks an editor can stack on the Python Venezuela home page.

Each block is one section: a hero, a row of ideas, a call to action, prose,
or a short row of figures. The home page shows a built-in layout when the
stream is empty.
"""

from django.utils.translation import gettext_lazy as _
from wagtail.blocks import CharBlock, ChoiceBlock, ListBlock, RichTextBlock, StreamBlock, StructBlock, TextBlock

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

VIDEO_CHOICES: tuple[tuple[str, str], ...] = (
    ('yes', _('Mostrar el video')),
    ('no', _('Sin video')),
)


class LinkBlock(StructBlock):
    """A label and a URL, including site paths and in-page anchors."""

    label = CharBlock(label=_('Etiqueta'), max_length=80)
    url = CharBlock(
        label=_('Enlace'),
        max_length=300,
        help_text=_('Ruta (/blog/), ancla (#participar) o dirección completa.'),
    )

    class Meta:
        """How the link is labeled inside the editor."""

        icon = 'link'
        label = _('Enlace')


class HeroBlock(StructBlock):
    """The opening section: a title, a short text, links, and the optional video."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160)
    text = TextBlock(label=_('Texto'), required=False)
    links = ListBlock(LinkBlock(), label=_('Enlaces'), required=False)
    show_video = ChoiceBlock(
        label=_('Video'),
        choices=VIDEO_CHOICES,
        default='yes',
        required=False,
    )
    anchor = CharBlock(
        label=_('Ancla'),
        max_length=80,
        required=False,
        help_text=_('Opcional. Sin el símbolo #. Se guarda en minúsculas y guiones.'),
    )

    class Meta:
        """Template and picker label for the hero."""

        icon = 'home'
        label = _('Hero')
        group = _('Portada')
        template = 'pyve_site/blocks/hero_block.html'


class FeatureItemBlock(StructBlock):
    """One card in the feature grid."""

    title = CharBlock(label=_('Título'), max_length=80)
    text = TextBlock(label=_('Texto'))
    href = CharBlock(label=_('Enlace'), max_length=300, required=False)
    href_label = CharBlock(label=_('Etiqueta del enlace'), max_length=80, required=False)

    class Meta:
        """Picker label for a single feature card."""

        icon = 'doc-empty'
        label = _('Idea')


class FeatureGridBlock(StructBlock):
    """A heading plus a row of short feature cards."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160)
    intro = TextBlock(label=_('Introducción'), required=False)
    features = ListBlock(FeatureItemBlock(), label=_('Ideas'))
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Template and picker label for the feature grid."""

        icon = 'grip'
        label = _('Rejilla')
        group = _('Portada')
        template = 'pyve_site/blocks/feature_grid_block.html'


class CallToActionBlock(StructBlock):
    """A short invitation with one button."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160)
    text = TextBlock(label=_('Texto'), required=False)
    button_label = CharBlock(label=_('Botón'), max_length=80)
    button_url = CharBlock(label=_('Destino del botón'), max_length=300)
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Template and picker label for a call to action."""

        icon = 'pick'
        label = _('Llamado')
        group = _('Portada')
        template = 'pyve_site/blocks/call_to_action_block.html'


class RichTextSectionBlock(StructBlock):
    """A prose section with an optional heading."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160, required=False)
    body = RichTextBlock(label=_('Texto'), features=list(RICH_TEXT_FEATURES))
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Template and picker label for a rich text section."""

        icon = 'doc-full'
        label = _('Texto')
        group = _('Portada')
        template = 'pyve_site/blocks/rich_text_block.html'


class StatItemBlock(StructBlock):
    """One figure or short word, with a label under it."""

    value = CharBlock(label=_('Valor'), max_length=40)
    label = CharBlock(label=_('Etiqueta'), max_length=120)
    detail = CharBlock(label=_('Detalle'), max_length=160, required=False)

    class Meta:
        """Picker label for a single stat."""

        icon = 'list-ol'
        label = _('Cifra')


class StatsCalloutBlock(StructBlock):
    """A highlighted note with a row of figures or short words."""

    eyebrow = CharBlock(label=_('Encabezado corto'), max_length=80, required=False)
    title = CharBlock(label=_('Título'), max_length=160, required=False)
    text = TextBlock(label=_('Texto'), required=False)
    stats = ListBlock(StatItemBlock(), label=_('Cifras'), required=False)
    anchor = CharBlock(label=_('Ancla'), max_length=80, required=False)

    class Meta:
        """Template and picker label for the stats callout."""

        icon = 'warning'
        label = _('Cifras y nota')
        group = _('Portada')
        template = 'pyve_site/blocks/stats_callout_block.html'


class HomePageStreamBlock(StreamBlock):
    """The sections an editor can place on the home page, in any order."""

    hero = HeroBlock()
    feature_grid = FeatureGridBlock()
    call_to_action = CallToActionBlock()
    rich_text = RichTextSectionBlock()
    stats_callout = StatsCalloutBlock()

    class Meta:
        """Picker label for the home page stream."""

        label = _('Secciones de la portada')
