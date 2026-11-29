"""Las traducciones publicadas de una página, leídas una sola vez por petición.

El head (hreflang) y el selector de idioma necesitan la misma lista. Los posts
y el resto del contenido se escriben en español; el inglés aparece aquí solo
cuando de verdad hay una página publicada en ese idioma.
"""

from django.conf import settings
from django.http import HttpRequest
from wagtail.models import Page

from pyve_web.pyve_site.core.privacy import PrivacyLedger


class PageTranslations:
    """Traducciones en vivo de una página, guardadas en la petición."""

    REQUEST_CACHE = 'pyve_page_translations'

    @classmethod
    def pages(cls, *, page, request: HttpRequest | None) -> list[Page]:
        """Devuelve las traducciones publicadas. La segunda llamada no vuelve a la base."""
        if page is None or not getattr(page, 'translation_key', None):
            return []
        if request is not None:
            cached = getattr(request, cls.REQUEST_CACHE, None)
            if cached is not None and cached[0] == page.translation_key:
                return cached[1]
        found = list(
            PrivacyLedger.only_public(
                Page.objects.filter(translation_key=page.translation_key).live().select_related('locale')
            )
        )
        if request is not None:
            setattr(request, cls.REQUEST_CACHE, (page.translation_key, found))
        return found

    @classmethod
    def path_for(cls, *, page, request: HttpRequest | None, language_code: str) -> str:
        """La ruta de esta página en ese idioma, o el inicio de ese idioma si no hay traducción."""
        for translated in cls.pages(page=page, request=request):
            if translated.locale.language_code != language_code:
                continue
            url = translated.get_url(request=request)
            if url:
                return url
        return home_in(language_code=language_code)


def home_in(*, language_code: str) -> str:
    """El inicio público de un idioma. El español vive en / y el resto lleva prefijo."""
    if language_code == settings.LANGUAGE_CODE:
        return '/'
    return f'/{language_code}/'
