"""Public Wagtail pages for Python Venezuela.

The home page can carry editorial sections and a short list of featured posts.
The blog index holds posts, and each post keeps an excerpt, a date, and a body.
Pages that invite someone to join share one signup form.
"""

from django.contrib.auth import get_user_model
from django.db import models
from django.http import HttpRequest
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

from pyve_web.pyve_site.core.blocks import HomePageStreamBlock
from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm


class PullQuoteBlock(StructBlock):
    """A quotation and the person it is attributed to, inside a blog post."""

    quote = TextBlock('quote')
    attribution = CharBlock()


class ImageBlock(StructBlock):
    """An image with a caption and a left, right, or center alignment."""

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
    """The kinds of content a blog post can mix in its body."""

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
    """Loads one image rendition for every post the cards will display.

    The image tag would otherwise ask the database once per picture.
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
    """Puts the community signup form on pages that invite people to join."""

    signup_source: str = 'page'

    def get_context(self, request: HttpRequest, *args: object, **kwargs: object) -> dict[str, object]:
        """Adds an unbound signup form and keeps the rest of the page context."""
        context = super().get_context(request, *args, **kwargs)
        context['subscriber_form'] = PyVESubscriberModelForm(initial={'source': self.signup_source})
        return context


class PyVEHomePageModel(CommunitySignupMixIn, Page):
    """The public home page, with optional sections and a featured-post count."""

    template = 'pyve_site/home_page.html'
    signup_source = 'home-page'

    featured_posts = models.PositiveIntegerField(default=3)
    body = StreamField(
        HomePageStreamBlock(),
        blank=True,
        help_text=gettext_lazy(
            'Secciones de la portada. Si queda vacío, se muestra la portada predeterminada.'
        ),
    )

    content_panels = Page.content_panels + [
        FieldPanel('featured_posts'),
        FieldPanel('body'),
    ]

    def get_blog_page(self) -> 'PyVEBlogPageModel | None':
        """Returns the live blog published directly under this home page."""
        return PyVEBlogPageModel.objects.live().child_of(self).first()

    def get_featured_posts(self) -> list:
        """Returns featured posts in this page's language, newest first."""
        posts = list(
            PyVEBlogPostPageModel.objects.live()
            .filter(featured=True, locale=self.locale)
            .select_related('locale', 'owner', 'owner__wagtail_userprofile')
            .order_by('-publish_date')[: self.featured_posts]
        )
        attach_image_renditions(posts=posts, spec='fill-800x450')
        return posts

    def get_context(self, request: HttpRequest, *args: object, **kwargs: object) -> dict[str, object]:
        """Adds featured posts on top of the shared signup form."""
        context = super().get_context(request, *args, **kwargs)
        context['featured_posts'] = self.get_featured_posts()
        return context

    class Meta:
        """Admin name for the home page type."""

        verbose_name = _('PyVE Home Page')
        verbose_name_plural = _('PyVE Home Pages')


class PyVEBlogPageModel(Page):
    """The blog index. Posts are its only allowed children."""

    template = 'pyve_site/blog_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types = ['pyve_site.PyVEBlogPostPageModel']

    def get_posts(self) -> list:
        """Returns this blog's public posts, newest first."""
        posts = list(
            PyVEBlogPostPageModel.objects.live()
            .public()
            .child_of(self)
            .select_related('locale', 'owner', 'owner__wagtail_userprofile')
            .order_by('-publish_date', '-id')
        )
        attach_image_renditions(posts=posts, spec='fill-800x450')
        return posts

    class Meta:
        """Admin name for the blog index type."""

        verbose_name = _('PyVE Blog Page')
        verbose_name_plural = _('PyVE Blog Pages')


class PyVEBlogPostPageModel(CommunitySignupMixIn, Page):
    """A single blog post, with an excerpt, a date, and a stream of body content."""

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
        """Loads the author profile and the header image with the rendition the template uses."""
        context = super().get_context(request, *args, **kwargs)
        if self.owner_id:
            self.owner = get_user_model().objects.select_related('wagtail_userprofile').get(pk=self.owner_id)
        attach_image_renditions(posts=[self], spec='width-1600')
        return context

    class Meta:
        """Admin name for a blog post."""

        verbose_name = _('PyVE Blog Post')
        verbose_name_plural = _('PyVE Blog Posts')
