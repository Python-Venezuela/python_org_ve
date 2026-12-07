"""Documento iCalendar armado con los eventos publicados de PyVE."""

from collections.abc import Iterable
from datetime import datetime

from django.http import HttpRequest
from django.utils import timezone
from django.utils.html import strip_tags

from pyve_web.pyve_site.models import EventPageModel


class EventCalendarBuilder:
    """Convierte los eventos en vivo en un calendario RFC 5545."""

    PRODID = '-//Python Venezuela//Eventos PyVE//ES'
    FOLD_AT_OCTETS = 75

    def __init__(
        self,
        events: Iterable[EventPageModel],
        calendar_name: str,
        request: HttpRequest | None = None,
    ) -> None:
        """Guarda los eventos, el título del calendario y la petición con la que se arman las URLs."""
        self.events = list(events)
        self.calendar_name = calendar_name
        self.request = request

    def render(self) -> str:
        """Devuelve el calendario completo, con el salto CRLF al final."""
        lines = [
            'BEGIN:VCALENDAR',
            'VERSION:2.0',
            f'PRODID:{self.PRODID}',
            'CALSCALE:GREGORIAN',
            'METHOD:PUBLISH',
            self.fold_line(line=f'X-WR-CALNAME:{self.escape_text(value=self.calendar_name)}'),
            'X-WR-TIMEZONE:America/Caracas',
        ]
        for event in self.events:
            lines.extend(self.event_lines(event=event))
        lines.append('END:VCALENDAR')
        return '\r\n'.join(lines) + '\r\n'

    def event_lines(self, event: EventPageModel) -> list[str]:
        """Devuelve las líneas VEVENT de una página, con el texto doblado y escapado."""
        language = event.locale.language_code
        lines = [
            'BEGIN:VEVENT',
            f'UID:{event.translation_key}-{language}@python.org.ve',
            f'DTSTAMP:{self.utc_stamp(moment=timezone.now())}',
            f'DTSTART:{self.utc_stamp(moment=event.starts_at_utc())}',
            f'DTEND:{self.utc_stamp(moment=event.ends_at_utc())}',
            self.fold_line(line=f'SUMMARY:{self.escape_text(value=event.title)}'),
            'STATUS:CONFIRMED',
        ]
        location = self.location_text(event=event)
        if location:
            lines.append(self.fold_line(line=f'LOCATION:{self.escape_text(value=location)}'))
        description = self.description_text(event=event)
        if description:
            lines.append(self.fold_line(line=f'DESCRIPTION:{self.escape_text(value=description)}'))
        page_url = self.page_url(event=event)
        if page_url:
            lines.append(self.fold_line(line=f'URL:{self.escape_text(value=page_url)}'))
        lines.append('END:VEVENT')
        return lines

    def location_text(self, event: EventPageModel) -> str:
        """Junta el lugar físico y el enlace en línea cuando existen los dos."""
        parts: list[str] = []
        if event.location:
            parts.append(event.location)
        if event.online_url:
            parts.append(event.online_url)
        return ' — '.join(parts)

    def description_text(self, event: EventPageModel) -> str:
        """Descripción en texto plano, charlas, enlace de registro y el nombre de la zona horaria.

        El resumen de cada charla entra sin etiquetas, para que el calendario no reciba HTML.
        """
        chunks: list[str] = []
        plain = ' '.join(strip_tags(event.description).split())
        if plain:
            chunks.append(plain)
        for talk in event.talks.all():
            speaker = f' ({talk.speaker_name})' if talk.speaker_name else ''
            chunks.append(f'{talk.title}{speaker}')
            plain_summary = talk.plain_summary()
            if plain_summary:
                chunks.append(plain_summary)
        if event.registration_url:
            chunks.append(event.registration_url)
        if event.timezone_name:
            chunks.append(event.timezone_name)
        return '\n'.join(chunks)

    def page_url(self, event: EventPageModel) -> str:
        """URL pública absoluta del evento, o una cadena vacía si no se puede armar."""
        if self.request is None:
            return ''
        url = event.get_full_url(request=self.request)
        return url or ''

    @staticmethod
    def utc_stamp(moment: datetime) -> str:
        """Formatea una fecha con zona como marca de tiempo UTC de iCalendar."""
        utc_moment = moment.astimezone(tz=timezone.UTC)
        return utc_moment.strftime('%Y%m%dT%H%M%SZ')

    @staticmethod
    def escape_text(value: str) -> str:
        """Escapa comas, punto y coma, barras invertidas y saltos de línea en un valor TEXT."""
        return (
            value.replace('\\', '\\\\')
            .replace('\r\n', '\n')
            .replace('\r', '\n')
            .replace('\n', '\\n')
            .replace(',', '\\,')
            .replace(';', '\\;')
        )

    @classmethod
    def fold_line(cls, line: str) -> str:
        """Dobla una línea de contenido a los 75 octetos, sin partir un carácter UTF-8."""
        if len(line.encode('utf-8')) <= cls.FOLD_AT_OCTETS:
            return line
        pieces: list[str] = []
        remaining = line
        first = True
        while remaining:
            budget = cls.FOLD_AT_OCTETS if first else cls.FOLD_AT_OCTETS - 1
            if len(remaining.encode('utf-8')) <= budget:
                pieces.append(remaining)
                break
            cut = budget
            while cut > 0 and len(remaining[:cut].encode('utf-8')) > budget:
                cut -= 1
            if cut == 0:
                cut = 1
            pieces.append(remaining[:cut])
            remaining = remaining[cut:]
            first = False
        return '\r\n '.join(pieces)
