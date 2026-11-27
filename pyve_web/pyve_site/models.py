from django.db import models
from wagtail.blocks import CharBlock, ChoiceBlock, ListBlock, RichTextBlock, StreamBlock, StructBlock, TextBlock
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.embeds.blocks import EmbedBlock
from wagtail.fields import RichTextField, StreamField
from wagtail.images.blocks import ImageChooserBlock
from wagtail.models import Page
from wagtail.admin.panels import FieldPanel
from wagtail.search import index
from django.utils.translation import gettext as _

from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm


class PullQuoteBlock(StructBlock):
    quote = TextBlock('quote')
    attribution = CharBlock()


class ImageBlock(StructBlock):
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


class PyVEHomePageModel(Page):
    template = 'pyve_site/home_page.html'

    featured_posts = models.PositiveIntegerField(default=3)

    content_panels = Page.content_panels + [
        FieldPanel('featured_posts'),
    ]

    def get_blog_page(self):
        return PyVEBlogPageModel.objects.live().child_of(self).first()

    def get_featured_posts(self):
        return (
            PyVEBlogPostPageModel.objects.live()
            .filter(featured=True, locale=self.locale)
            .order_by('-publish_date')[: self.featured_posts]
        )

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context['subscriber_form'] = PyVESubscriberModelForm(initial={'source': 'home-page'})
        context['featured_posts'] = self.get_featured_posts()
        return context

    class Meta:
        verbose_name = _('PyVE Home Page')
        verbose_name_plural = _('PyVE Home Pages')


class PyVEBlogPageModel(Page):
    template = 'pyve_site/blog_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types = ['pyve_site.PyVEBlogPostPageModel']

    class Meta:
        verbose_name = _('PyVE Blog Page')
        verbose_name_plural = _('PyVE Blog Pages')


class PyVEBlogPostPageModel(Page):
    template = 'pyve_site/blog_post_page.html'
    parent_page_types = ['pyve_site.PyVEBlogPageModel']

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

    class Meta:
        verbose_name = _('PyVE Blog Post')
        verbose_name_plural = _('PyVE Blog Posts')

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context['subscriber_form'] = PyVESubscriberModelForm(initial={'source': 'blog-post'})
        return context
