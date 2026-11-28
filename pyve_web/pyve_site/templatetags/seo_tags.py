"""Template tags that prepare the public page metadata."""

import json
from html import unescape
from urllib.parse import urljoin

from django import template
from django.http import HttpRequest
from django.templatetags.static import static
from django.utils import translation
from django.utils.html import strip_tags
from django.utils.safestring import SafeString, mark_safe
from django.utils.translation import gettext as _

from pyve_web.pyve_site.models import PyVEBlogPageModel, PyVEBlogPostPageModel, PyVEHomePageModel

register = template.Library()


def seo_title(page) -> str:
    """Prefers the editorial title and uses a default when it is missing."""
    if page.seo_title:
        return page.seo_title
    if isinstance(page, PyVEHomePageModel):
        return _('Python Venezuela - Comunidad Venezolana de Pythonistas')
    return page.title


def seo_description(page) -> str:
    """Chooses the editorial description, or a fallback for the page type."""
    if page.search_description:
        return page.search_description
    if isinstance(page, PyVEBlogPostPageModel) and page.excerpt:
        return ' '.join(unescape(strip_tags(page.excerpt)).split())
    if isinstance(page, PyVEBlogPageModel):
        return _('Noticias, tutoriales y artículos sobre la comunidad Python en Venezuela.')
    return _(
        'Comunidad de Python en Venezuela. Únete para aprender, compartir y crecer con la tecnología Python en nuestro país.'
    )


def seo_page_url(page, request: HttpRequest | None) -> str | None:
    """Resolves the public URL in the page language without changing the current language."""
    with translation.override(page.locale.language_code):
        return page.get_full_url(request=request)


def seo_image_url(page, canonical: str) -> str:
    """Uses the article image, or the community logo."""
    image_path = static('pyve_web/assets/pyve_logo_256.png')
    if isinstance(page, PyVEBlogPostPageModel) and page.featured_image:
        image_path = page.featured_image.get_rendition('fill-1200x630').url
    return urljoin(canonical, image_path)


def seo_alternate_urls(page, request: HttpRequest | None) -> list[tuple[str, str]]:
    """Includes only published translations the public can open."""
    translations = page.get_translations(inclusive=True).live().public().select_related('locale')
    alternates = []
    for translated_page in translations:
        url = seo_page_url(page=translated_page, request=request)
        if url:
            alternates.append((translated_page.locale.language_code, url))
    return alternates


def seo_article_data(page, canonical: str, image: str) -> dict:
    """Describes the article, including the image and author when they exist."""
    data = {
        '@context': 'https://schema.org',
        '@type': 'BlogPosting',
        'headline': page.title,
        'datePublished': page.publish_date.isoformat(),
        'mainEntityOfPage': canonical,
    }
    if page.featured_image:
        data['image'] = image
    if page.owner:
        data['author'] = {
            '@type': 'Person',
            'name': page.owner.get_full_name() or page.owner.username,
        }
    return data


def seo_structured_data(page, canonical: str, image: str, description: str) -> SafeString | None:
    """Builds JSON-LD for the home page or an article, safe to place in HTML."""
    if isinstance(page, PyVEHomePageModel):
        data = {
            '@context': 'https://schema.org',
            '@type': 'Organization',
            'name': 'Python Venezuela',
            'url': canonical,
            'logo': image,
            'sameAs': ['https://x.com/PyVEOficial', 'https://github.com/Python-Venezuela'],
            'description': description,
        }
    elif isinstance(page, PyVEBlogPostPageModel):
        data = seo_article_data(page=page, canonical=canonical, image=image)
    else:
        return None

    encoded = json.dumps(data, ensure_ascii=True)
    # Keep editorial text from closing the script tag.
    escaped = encoded.replace('&', '\\u0026').replace('<', '\\u003C').replace('>', '\\u003E')
    return mark_safe(escaped)


@register.simple_tag(takes_context=True)
def page_seo(context, page) -> dict:
    """Prepares the metadata the page template prints in the head."""
    if not page:
        return {}

    request = context.get('request')
    title = seo_title(page=page)
    description = seo_description(page=page)
    canonical = seo_page_url(page=page, request=request)
    if not canonical:
        return {'title': title, 'description': description}

    image = seo_image_url(page=page, canonical=canonical)
    return {
        'title': title,
        'description': description,
        'canonical': canonical,
        'image': image,
        'is_article': isinstance(page, PyVEBlogPostPageModel),
        'alternates': seo_alternate_urls(page=page, request=request),
        'structured_data': seo_structured_data(
            page=page,
            canonical=canonical,
            image=image,
            description=description,
        ),
    }
