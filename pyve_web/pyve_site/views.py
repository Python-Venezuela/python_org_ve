"""Vistas públicas que no son páginas de Wagtail.

El calendario de eventos sale por aquí. El resto del sitio lo sirve Wagtail.
"""

from django.conf import settings
from django.http import FileResponse, HttpRequest, HttpResponse
from django.utils import translation
from django.views import View

from pyve_web.pyve_site.core.brand import WORDMARK_EMAIL_FILENAME, email_wordmark_file
from pyve_web.pyve_site.core.privacy import PrivacyLedger
from pyve_web.pyve_site.event_calendar import EventCalendarBuilder
from pyve_web.pyve_site.models import EventPageModel


class EventsICalFeedView(View):
    """Sirve el calendario público de eventos del idioma activo."""

    def get(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """Devuelve los eventos en vivo de este idioma como un archivo iCalendar."""
        language = translation.get_language() or settings.LANGUAGE_CODE
        events = PrivacyLedger.only_public(
            EventPageModel.objects.live().filter(locale__language_code=language).prefetch_related('talks')
        ).order_by('start_at')
        payload = EventCalendarBuilder(
            events=events,
            calendar_name='Python Venezuela',
            request=request,
        ).render()
        response = HttpResponse(content=payload, content_type='text/calendar; charset=utf-8')
        response['Content-Disposition'] = 'inline; filename="pyve-eventos.ics"'
        return response


class EmailWordmarkView(View):
    """Sirve el wordmark azul marino para que el correo lo cargue sin storage firmado."""

    def get(self, request: HttpRequest) -> FileResponse:
        """Abre el PNG del repositorio y lo entrega como imagen pública."""
        wordmark = email_wordmark_file().open(mode='rb')
        response = FileResponse(
            wordmark,
            content_type='image/png',
            filename=WORDMARK_EMAIL_FILENAME,
        )
        response['Cache-Control'] = 'public, max-age=86400'
        return response
