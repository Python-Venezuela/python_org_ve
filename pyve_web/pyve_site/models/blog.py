"""Portada, blog y la página para apuntarse a la lista.

La portada muestra los eventos que vienen, los que ya pasaron y una lista corta de posts destacados.
El índice del blog guarda los posts, y cada post tiene extracto, fecha y cuerpo.
Las páginas que invitan a sumarse comparten el mismo formulario.

Los bloques del cuerpo de un post viven aquí porque el campo se arma con ellos.
No son modelos: la migración los guarda como bloques normales de Wagtail.
"""

from datetime import datetime, time

from django.contrib.auth import get_user_model
from django.db import models
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from wagtail.admin.panels import FieldPanel
from wagtail.blocks import CharBlock, ChoiceBlock, ListBlock, RichTextBlock, StreamBlock, StructBlock, TextBlock
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.embeds.blocks import EmbedBlock
from wagtail.fields import RichTextField, StreamField
from wagtail.images.blocks import ImageChooserBlock
from wagtail.models import Page
from wagtail.search import index

from pyve_web.pyve_site.community import CommunityNavigation
from pyve_web.pyve_site.core.blocks import HomePageStreamBlock
from pyve_web.pyve_site.core.privacy import PrivacyLedger, PublicPageMixIn
from pyve_web.pyve_site.models.hub import EventPageModel, attach_event_covers
from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm

# Texto de la página /unirse/ cuando el editor todavía no escribió el suyo.
JOIN_LIST_SLUG = 'unirse'
JOIN_LIST_PATH = '/unirse/'
JOIN_LIST_HEADLINE = 'Únete a la lista de avisos'
JOIN_LIST_INTRO = (
    'El grupo de WhatsApp es la comunidad principal: ahí se conversa. '
    'Telegram es la comunidad original, y también se conversa. '
    'La lista de correo es para los anuncios.'
)
JOIN_LIST_SEO_TITLE = 'Únete a la lista | Python Venezuela'
JOIN_LIST_SEARCH_DESCRIPTION = (
    'Apúntate a la lista de avisos de Python Venezuela. '
    'En WhatsApp y en Telegram se conversa. Por el correo llegan los anuncios.'
)


class PullQuoteBlock(StructBlock):
    """Una cita y la persona a quien se le atribuye, dentro de un post."""

    quote = TextBlock('quote')
    attribution = CharBlock()


class ImageBlock(StructBlock):
    """Una imagen con pie de foto, alineada a la izquierda, a la derecha o al centro."""

    image = ImageChooserBlock()
    caption = RichTextBlock(features=['bold', 'italic'])
    alignment = ChoiceBlock(
        choices=[
            ('left', _('Alineado a la izquierda')),
            ('right', _('Alineado a la derecha')),
            ('center', _('Centrado')),
        ],
        default='left',
    )


class BodyStreamBlock(StreamBlock):
    """Los tipos de contenido que un post puede mezclar en el cuerpo."""

    heading = CharBlock(classname='full title')
    paragraph = RichTextBlock(
        features=[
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
        ]
    )
    image = ImageBlock()
    list = ListBlock(CharBlock())
    pullquote = PullQuoteBlock()
    embed = EmbedBlock()
    document = DocumentChooserBlock()


def attach_image_renditions(*, posts: list, spec: str) -> None:
    """Carga el recorte de imagen de cada post que van a mostrar las tarjetas.

    Si no, la etiqueta de imagen le pegaría a la base de datos una vez por foto.
    """
    from wagtail.images import get_image_model

    image_ids = [post.featured_image_id for post in posts if post.featured_image_id]
    if not image_ids:
        return
    images = get_image_model().objects.filter(id__in=image_ids).prefetch_renditions(spec)
    images_by_id = {image.id: image for image in images}
    for post in posts:
        image = images_by_id.get(post.featured_image_id)
        if image is not None:
            post.featured_image = image


class CommunitySignupMixIn:
    """Pone el formulario de la lista en las páginas que invitan a sumarse."""

    signup_source: str = 'page'

    def get_context(self, request: HttpRequest, *args: object, **kwargs: object) -> dict[str, object]:
        """Agrega el formulario vacío y deja el resto del contexto como estaba."""
        context = super().get_context(request, *args, **kwargs)
        context['subscriber_form'] = PyVESubscriberModelForm(initial={'source': self.signup_source})
        return context


class PyVEHomePageModel(PublicPageMixIn, CommunitySignupMixIn, Page):
    """La portada pública. El texto es la convocatoria y vive en la plantilla.

    «Qué está pasando» siempre muestra el texto fijo. Si hay eventos
    publicados de hoy en adelante, salen debajo de ese texto.
    Más abajo, si hubo eventos, salen los que ya empezaron.

    El campo body se queda porque las migraciones ya lo crearon. La plantilla
    no lo pinta, y tampoco está en el editor: un cuerpo viejo no puede
    volver a publicar el texto anterior.
    """

    template = 'pyve_site/home_page.html'
    signup_source = 'home-page'

    featured_posts = models.PositiveIntegerField(default=3)
    upcoming_event_count = models.PositiveIntegerField(
        default=3,
        verbose_name=gettext_lazy('Cuántos próximos mostrar'),
        help_text=gettext_lazy(
            'En «Qué está pasando» salen los eventos publicados de hoy en adelante, '
            'el más próximo primero. Si no hay ninguno, se queda el texto fijo.'
        ),
    )
    past_event_count = models.PositiveIntegerField(
        default=4,
        verbose_name=gettext_lazy('Cuántos pasados mostrar'),
        help_text=gettext_lazy(
            'Debajo salen los eventos publicados que ya empezaron, el más reciente primero. '
            'Cero esconde esa sección.'
        ),
    )
    body = StreamField(
        HomePageStreamBlock(),
        blank=True,
        help_text=gettext_lazy('No se muestra. La portada pública es la convocatoria de la plantilla.'),
    )

    content_panels = Page.content_panels + [
        FieldPanel('featured_posts'),
        FieldPanel('upcoming_event_count'),
        FieldPanel('past_event_count'),
    ]

    def get_blog_page(self) -> 'PyVEBlogPageModel | None':
        """Devuelve el blog en vivo publicado justo debajo de esta portada."""
        return PyVEBlogPageModel.objects.live().child_of(self).first()

    def get_hub_pages(self) -> list[Page]:
        """Devuelve las páginas vivas del hub, en el orden del menú."""
        return CommunityNavigation.pages_under(home=self)

    def get_featured_posts(self) -> list:
        """Devuelve los posts destacados publicados en el idioma de esta página.

        La franja del blog se omite cuando esta lista llega vacía.
        """
        posts = list(
            PrivacyLedger.only_public(
                PyVEBlogPostPageModel.objects.live()
                .filter(featured=True, locale_id=self.locale_id)
                .select_related('owner', 'owner__wagtail_userprofile')
                .order_by('-publish_date')
            )[: self.featured_posts]
        )
        attach_image_renditions(posts=posts, spec='fill-800x450')
        return posts

    def start_of_today(self) -> datetime:
        """Medianoche de hoy, en la zona del sitio. Desde ahí un evento ya es pasado."""
        midnight = datetime.combine(timezone.localdate(), time.min)
        return timezone.make_aware(value=midnight)

    def public_events(self) -> QuerySet[EventPageModel]:
        """Eventos publicados y públicos, en el idioma de esta portada."""
        return PrivacyLedger.only_public(EventPageModel.objects.live().filter(locale_id=self.locale_id))

    def get_upcoming_events(self) -> list[EventPageModel]:
        """Eventos públicos de este idioma que empiezan hoy o después.

        Van del más próximo al más lejano, hasta el número que se editó
        en la portada. Un borrador, uno privado o uno que empezó ayer no entra.
        La plantilla deja el texto fijo arriba. Si esta lista tiene eventos,
        los pinta debajo. Si queda vacía, se ve solo ese texto.
        """
        cached = getattr(self, '_upcoming_events_cache', None)
        if cached is not None:
            return cached
        limit = self.upcoming_event_count
        if limit < 1:
            self._upcoming_events_cache = []
            return self._upcoming_events_cache
        coming = self.public_events().filter(start_at__gte=self.start_of_today()).order_by('start_at', 'id')
        events = list(coming[:limit])
        attach_event_covers(events=events)
        self._upcoming_events_cache = events
        return events

    def get_past_events(self) -> list[EventPageModel]:
        """Eventos públicos de este idioma que empezaron antes de hoy.

        Van del más reciente al más viejo, hasta el número que se editó
        en la portada. Un borrador, uno privado o uno de hoy en adelante no entra.
        Si la lista queda vacía, la plantilla no pinta la sección.
        """
        limit = self.past_event_count
        if limit < 1:
            return []
        finished = self.public_events().filter(start_at__lt=self.start_of_today()).order_by('-start_at', '-id')
        events = list(finished[:limit])
        attach_event_covers(events=events)
        return events

    def get_context(self, request: HttpRequest, *args: object, **kwargs: object) -> dict[str, object]:
        """Suma los eventos que vienen, los que ya pasaron y los posts destacados."""
        context = super().get_context(request, *args, **kwargs)
        context['featured_posts'] = self.get_featured_posts()
        context['upcoming_events'] = self.get_upcoming_events()
        context['past_events'] = self.get_past_events()
        return context

    class Meta:
        """Nombre en el admin para el tipo de la portada."""

        verbose_name = _('PyVE Home Page')
        verbose_name_plural = _('PyVE Home Pages')


class PyVEBlogPageModel(PublicPageMixIn, Page):
    """El índice del blog. Los posts son las únicas hijas que acepta."""

    template = 'pyve_site/blog_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types = ['pyve_site.PyVEBlogPostPageModel']

    def get_posts(self) -> list:
        """Devuelve los posts públicos de este blog, del más nuevo al más viejo."""
        posts = list(
            PrivacyLedger.only_public(
                PyVEBlogPostPageModel.objects.live()
                .child_of(self)
                .select_related('owner', 'owner__wagtail_userprofile')
                .order_by('-publish_date', '-id')
            )
        )
        attach_image_renditions(posts=posts, spec='fill-800x450')
        return posts

    class Meta:
        """Nombre en el admin para el índice del blog."""

        verbose_name = _('PyVE Blog Page')
        verbose_name_plural = _('PyVE Blog Pages')


class PyVEBlogPostPageModel(PublicPageMixIn, CommunitySignupMixIn, Page):
    """Un post, con extracto, fecha y un stream en el cuerpo."""

    template = 'pyve_site/blog_post_page.html'
    parent_page_types = ['pyve_site.PyVEBlogPageModel']
    signup_source = 'blog-post'

    excerpt = RichTextField(blank=True, features=['bold', 'italic', 'link'], help_text='.')
    body = StreamField(
        [
            ('content', BodyStreamBlock()),
        ],
        use_json_field=True,
        blank=True,
        null=True,
    )
    publish_date = models.DateField(help_text=_('Fecha de publicación.'))
    featured_image = models.ForeignKey(
        'wagtailimages.Image',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
        help_text=_('Imagen destacada opcional para el post.'),
    )

    content_panels = Page.content_panels + [
        FieldPanel('excerpt'),
        FieldPanel('featured'),
        FieldPanel('featured_image'),
        FieldPanel('publish_date'),
        FieldPanel('owner'),
        FieldPanel('body'),
    ]

    search_fields = Page.search_fields + [
        index.SearchField('excerpt'),
        index.SearchField('body'),
        index.SearchField('owner'),
        index.FilterField('publish_date'),
    ]

    featured = models.BooleanField(default=False)

    def get_context(self, request: HttpRequest, *args: object, **kwargs: object) -> dict[str, object]:
        """Carga el perfil de quien escribe y la imagen de cabecera en el recorte que usa la plantilla."""
        context = super().get_context(request, *args, **kwargs)
        if self.owner_id:
            self.owner = get_user_model().objects.select_related('wagtail_userprofile').get(pk=self.owner_id)
        attach_image_renditions(posts=[self], spec='width-1600')
        return context

    class Meta:
        """Nombre en el admin para un post."""

        verbose_name = _('PyVE Blog Post')
        verbose_name_plural = _('PyVE Blog Posts')


class JoinListPageModel(PublicPageMixIn, CommunitySignupMixIn, Page):
    """La página para apuntarse a la lista de avisos. Vive en /unirse/."""

    template = 'pyve_site/join_list_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count = 1
    signup_source = 'unirse'

    headline = models.CharField(
        max_length=160,
        blank=True,
        default=JOIN_LIST_HEADLINE,
        verbose_name=gettext_lazy('Titular'),
        help_text=gettext_lazy('El título grande. Si lo dejas vacío, se usa el de siempre.'),
    )
    intro = models.TextField(
        blank=True,
        default=JOIN_LIST_INTRO,
        verbose_name=gettext_lazy('Introducción'),
        help_text=gettext_lazy(
            'WhatsApp es la comunidad principal y Telegram la original. La lista es para los anuncios.'
        ),
    )

    content_panels = Page.content_panels + [
        FieldPanel(field_name='headline'),
        FieldPanel(field_name='intro'),
    ]

    search_fields = Page.search_fields + [
        index.SearchField(field_name='headline'),
        index.SearchField(field_name='intro'),
    ]

    def public_headline(self) -> str:
        """El titular que se ve. Si el campo está vacío, queda el de siempre."""
        text = (self.headline or '').strip()
        if text:
            return text
        return JOIN_LIST_HEADLINE

    def public_intro(self) -> str:
        """La explicación corta. Si el campo está vacío, queda la de siempre."""
        text = (self.intro or '').strip()
        if text:
            return text
        return JOIN_LIST_INTRO

    class Meta:
        """Nombre en el admin de la página para unirse a la lista."""

        verbose_name = gettext_lazy('Página para unirse a la lista')
        verbose_name_plural = gettext_lazy('Páginas para unirse a la lista')
