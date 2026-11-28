"""Vistas públicas que no son páginas de Wagtail.

El calendario de eventos sale por aquí. El resto del sitio lo sirve Wagtail.
"""

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.utils import translation
from django.views import View

from pyve_web.pyve_site.community import EventPageModel
from pyve_web.pyve_site.core.privacy import PrivacyLedger
from pyve_web.pyve_site.event_calendar import EventCalendarBuilder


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
