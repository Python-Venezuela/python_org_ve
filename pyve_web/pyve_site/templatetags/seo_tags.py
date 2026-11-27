import json
from html import unescape
from urllib.parse import urljoin

from django import template
from django.templatetags.static import static
from django.utils import translation
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _

from pyve_web.pyve_site.models import PyVEBlogPageModel, PyVEBlogPostPageModel, PyVEHomePageModel

register = template.Library()


@register.simple_tag(takes_context=True)
def page_seo(context, page):
    """Prepara los datos SEO que utiliza la plantilla de una página."""
    if not page:
        return {}
    return PageSEO(page=page, request=context.get('request')).as_dict()


class PageSEO:
    """Reúne los metadatos de una página a partir de sus campos de Wagtail."""

    def __init__(self, page, request):
        """Guarda la página y la petición para resolver sus URLs públicas."""
        self.page = page
        self.request = request

    def as_dict(self):
        """Devuelve los metadatos disponibles para la plantilla."""
        title = self.title()
        description = self.description()
        canonical = self.page_url(self.page)
        if not canonical:
            return {'title': title, 'description': description}

        image = self.image_url(canonical)
        return {
            'title': title,
            'description': description,
            'canonical': canonical,
            'image': image,
            'is_article': isinstance(self.page, PyVEBlogPostPageModel),
            'alternates': self.alternate_urls(),
            'structured_data': self.structured_data(canonical, image, description),
        }

    def title(self):
        """Prefiere el título editorial y usa uno predeterminado si falta."""
        if self.page.seo_title:
            return self.page.seo_title
        if isinstance(self.page, PyVEHomePageModel):
            return _('Python Venezuela - Comunidad Venezolana de Pythonistas')
        return self.page.title

    def description(self):
        """Elige la descripción editorial o una alternativa según el tipo de página."""
        if self.page.search_description:
            return self.page.search_description
        if isinstance(self.page, PyVEBlogPostPageModel) and self.page.excerpt:
            return ' '.join(unescape(strip_tags(self.page.excerpt)).split())
        if isinstance(self.page, PyVEBlogPageModel):
            return _('Noticias, tutoriales y artículos sobre la comunidad Python en Venezuela.')
        return _('Comunidad de Python en Venezuela. Únete para aprender, compartir y crecer con la tecnología Python en nuestro país.')

    def page_url(self, page):
        """Resuelve la URL con el idioma de la página, sin alterar el idioma actual."""
        with translation.override(page.locale.language_code):
            return page.get_full_url(request=self.request)

    def image_url(self, canonical):
        """Usa la imagen destacada del artículo o el logo de la comunidad."""
        image_path = static('pyve_web/assets/pyve_logo_256.png')
        if isinstance(self.page, PyVEBlogPostPageModel) and self.page.featured_image:
            image_path = self.page.featured_image.get_rendition('fill-1200x630').url
        return urljoin(canonical, image_path)

    def alternate_urls(self):
        """Incluye solo las traducciones publicadas y accesibles al público."""
        translations = self.page.get_translations(inclusive=True).live().public().select_related('locale')
        alternates = []
        for translated_page in translations:
            url = self.page_url(translated_page)
            if url:
                alternates.append((translated_page.locale.language_code, url))
        return alternates

    def structured_data(self, canonical, image, description):
        """Genera JSON-LD para la portada o un artículo y lo protege para HTML."""
        if isinstance(self.page, PyVEHomePageModel):
            data = {
                '@context': 'https://schema.org',
                '@type': 'Organization',
                'name': 'Python Venezuela',
                'url': canonical,
                'logo': image,
                'sameAs': ['https://x.com/PyVEOficial', 'https://github.com/Python-Venezuela'],
                'description': description,
            }
        elif isinstance(self.page, PyVEBlogPostPageModel):
            data = self.article_data(canonical, image)
        else:
            return None

        encoded = json.dumps(data, ensure_ascii=True)
        # Evita que el contenido editorial cierre la etiqueta script.
        escaped = encoded.replace('&', '\\u0026').replace('<', '\\u003C').replace('>', '\\u003E')
        return mark_safe(escaped)

    def article_data(self, canonical, image):
        """Describe el artículo e incluye imagen y autor cuando están disponibles."""
        data = {
            '@context': 'https://schema.org',
            '@type': 'BlogPosting',
            'headline': self.page.title,
            'datePublished': self.page.publish_date.isoformat(),
            'mainEntityOfPage': canonical,
        }
        if self.page.featured_image:
            data['image'] = image
        if self.page.owner:
            data['author'] = {
                '@type': 'Person',
                'name': self.page.owner.get_full_name() or self.page.owner.username,
            }
        return data