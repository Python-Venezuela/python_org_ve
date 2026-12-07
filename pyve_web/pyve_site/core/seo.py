"""Metadatos públicos de una página de Wagtail: título, descripción, URL canónica y JSON-LD."""

import json
from html import unescape
from urllib.parse import urljoin

from django.http import HttpRequest
from django.templatetags.static import static
from django.utils import translation
from django.utils.html import strip_tags
from django.utils.safestring import SafeString, mark_safe
from django.utils.translation import gettext as _

from pyve_web.pyve_site.core.brand import BRAND_OG_IMAGE
from pyve_web.pyve_site.core.locales import LocaleShelf
from pyve_web.pyve_site.core.translations import PageTranslations
from pyve_web.pyve_site.models import (
    EventPageModel,
    JoinListPageModel,
    PyVEBlogPageModel,
    PyVEBlogPostPageModel,
    PyVEHomePageModel,
)
from pyve_web.pyve_site.models.blog import JOIN_LIST_SEARCH_DESCRIPTION, JOIN_LIST_SEO_TITLE


class PageSEO:
    """Junta los metadatos que una página pública puede pintar en el head."""

    def __init__(self, *, page, request: HttpRequest | None) -> None:
        """Guarda la página y la petición con las que se arman las URLs públicas."""
        self.page = page
        self.request = request

    @classmethod
    def metadata(cls, *, page, request: HttpRequest | None) -> dict:
        """Devuelve un diccionario vacío cuando la plantilla no tiene página."""
        if not page:
            return {}
        return cls(page=page, request=request).as_dict()

    def as_dict(self) -> dict:
        """Devuelve los campos que la plantilla del head imprime."""
        title = self.title()
        description = self.description()
        canonical = self.page_url(page=self.page)
        if not canonical:
            return {'title': title, 'description': description}

        image = self.image_url(canonical=canonical)
        return {
            'title': title,
            'description': description,
            'canonical': canonical,
            'image': image,
            'locale': self.language_of(self.page),
            'is_article': isinstance(self.page, PyVEBlogPostPageModel),
            'alternates': self.alternate_urls(),
            'structured_data': self.structured_data(canonical=canonical, image=image, description=description),
        }

    def title(self) -> str:
        """Prefiere el título editorial y, si falta, usa uno de reserva."""
        if self.page.seo_title:
            return self.page.seo_title
        if isinstance(self.page, PyVEHomePageModel):
            return _('Python Venezuela | Uniendo esfuerzos en 2026')
        if isinstance(self.page, JoinListPageModel):
            return JOIN_LIST_SEO_TITLE
        return self.page.title

    def description(self) -> str:
        """Elige la descripción editorial o, si no hay, una según el tipo de página.

        La portada usa una frase fija. Una descripción vieja guardada en
        Wagtail no puede volver a salir en buscadores.
        """
        if isinstance(self.page, PyVEHomePageModel):
            return _(
                'En 2026 estamos uniendo esfuerzos para reunir a quienes programan en Python '
                'en Venezuela y en el exterior. Únete en WhatsApp, en Telegram o en la lista.'
            )
        if self.page.search_description:
            return self.page.search_description
        if isinstance(self.page, PyVEBlogPostPageModel) and self.page.excerpt:
            return ' '.join(unescape(strip_tags(self.page.excerpt)).split())
        if isinstance(self.page, PyVEBlogPageModel):
            return _('Noticias, tutoriales y artículos sobre la comunidad Python en Venezuela.')
        if isinstance(self.page, EventPageModel):
            return self.page.summary_text()
        if isinstance(self.page, JoinListPageModel):
            return JOIN_LIST_SEARCH_DESCRIPTION
        return _(
            'Comunidad de Python en Venezuela. Únete para aprender, compartir y crecer con la tecnología Python en nuestro país.'
        )

    def page_url(self, *, page) -> str | None:
        """Resuelve la URL pública en el idioma de esa página, sin cambiar el idioma actual."""
        with translation.override(self.language_of(page)):
            return page.get_full_url(request=self.request)

    @staticmethod
    def language_of(page) -> str:
        """El código de idioma de la página. Si esta petición ya lo leyó, no vuelve a la base."""
        shelf = LocaleShelf.current()
        if shelf is not None:
            found = shelf.by_id.get(page.locale_id)
            if found is not None:
                return found.language_code
        return page.locale.language_code

    def image_url(self, *, canonical: str) -> str:
        """Usa la imagen del artículo o, si no hay, el logo de la comunidad."""
        image_path = static(BRAND_OG_IMAGE)
        featured = None
        if isinstance(self.page, (PyVEBlogPostPageModel, EventPageModel)) and self.page.featured_image_id:
            featured = self.page.featured_image
        if featured is not None:
            image_path = featured.get_rendition('fill-1200x630').url
        return urljoin(canonical, image_path)

    def alternate_urls(self) -> list[tuple[str, str]]:
        """Incluye solo las traducciones publicadas que la gente puede abrir."""
        alternates = []
        for translated_page in PageTranslations.pages(page=self.page, request=self.request):
            url = self.page_url(page=translated_page)
            if url:
                alternates.append((translated_page.locale.language_code, url))
        return alternates

    def article_data(self, *, canonical: str, image: str) -> dict:
        """Describe el artículo, y mete la imagen y el autor cuando existen."""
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

    def website_data(self, *, canonical: str, image: str, description: str) -> dict:
        """Describe el sitio, quien lo mantiene y la organización, con el año 2026.

        La URL es la canónica de la página. En producción Wagtail la arma con
        el sitio www.python.org.ve.
        """
        organization = {
            '@type': 'Organization',
            'name': 'Python Venezuela',
            'url': canonical,
            'logo': image,
            'sameAs': ['https://x.com/PyVEOficial', 'https://github.com/Python-Venezuela'],
            'description': description,
            'foundingDate': '2026',
        }
        return {
            '@context': 'https://schema.org',
            '@type': 'WebSite',
            'url': canonical,
            'name': 'Python Venezuela',
            'description': description,
            'author': {
                '@type': 'Person',
                'name': 'Miguel Sanda',
                'email': 'mailto:miguel@python.org.ve',
            },
            'publisher': organization,
        }

    def upcoming_list(self) -> dict | None:
        """Lista los próximos de la portada. Si no hay, no se publica el bloque."""
        if not isinstance(self.page, PyVEHomePageModel):
            return None
        items = []
        for position, event in enumerate(self.page.get_upcoming_events(), start=1):
            url = self.page_url(page=event)
            if not url:
                continue
            items.append({'@type': 'ListItem', 'position': position, 'name': event.title, 'url': url})
        if not items:
            return None
        return {'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': items}

    def structured_data(self, *, canonical: str, image: str, description: str) -> list[SafeString] | None:
        """Arma el JSON-LD listo para el head. Puede ser más de un bloque."""
        documents: list[dict] = []
        if isinstance(self.page, PyVEHomePageModel):
            documents.append(self.website_data(canonical=canonical, image=image, description=description))
            listing = self.upcoming_list()
            if listing is not None:
                documents.append(listing)
        elif isinstance(self.page, PyVEBlogPostPageModel):
            documents.append(self.article_data(canonical=canonical, image=image))
        elif isinstance(self.page, EventPageModel):
            documents.append(self.page.event_schema(url=canonical, description=description, image=image))
        else:
            return None
        return [self.encode(data=document) for document in documents]

    @staticmethod
    def encode(data: dict) -> SafeString:
        """Serializa un diccionario y escapa lo que podría cerrar la etiqueta script."""
        encoded = json.dumps(data, ensure_ascii=True)
        escaped = encoded.replace('&', '\\u0026').replace('<', '\\u003C').replace('>', '\\u003E')
        return mark_safe(escaped)
