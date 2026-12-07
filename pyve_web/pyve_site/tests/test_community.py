"""Pruebas de las páginas del hub comunitario y del calendario iCal."""

from datetime import datetime, timedelta
from io import StringIO
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from wagtail.models import Locale, Page, Site

from pyve_web.pyve_site.event_calendar import EventCalendarBuilder
from pyve_web.pyve_site.models import (
    EventIndexPageModel,
    EventPageModel,
    EventTalkModel,
    OrganizerModel,
    OrganizersPageModel,
    PyVEHomePageModel,
    ResourcesPageModel,
)


class HubSiteTestCase(TestCase):
    """Crea la portada en español y el sitio por defecto del que cuelga el hub."""

    def setUp(self) -> None:
        """Publica una portada y la deja como raíz del sitio."""
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(title='Inicio', slug='inicio'))
        Site.objects.all().delete()
        Site.objects.create(
            hostname='localhost',
            port=80,
            root_page=self.home,
            is_default_site=True,
        )


class EventPageTests(HubSiteTestCase):
    """Las páginas de eventos separan lo que viene de lo que ya pasó, y conservan las charlas."""

    def setUp(self) -> None:
        """Agrega el índice de eventos bajo la portada."""
        super().setUp()
        self.index = self.home.add_child(
            instance=EventIndexPageModel(title='Eventos', slug='eventos', intro='<p>Agenda de la comunidad.</p>'),
        )

    def make_event(
        self,
        title: str,
        slug: str,
        start: datetime,
        end: datetime,
        live: bool = True,
        location: str = 'Caracas',
        online_url: str = '',
        registration_url: str = '',
        description: str = '',
    ) -> EventPageModel:
        """Publica un evento bajo el índice, salvo que live sea falso."""
        event = EventPageModel(
            title=title,
            slug=slug,
            start_at=start,
            end_at=end,
            timezone_name=EventPageModel.DEFAULT_TIMEZONE,
            location=location,
            online_url=online_url,
            registration_url=registration_url,
            description=description or f'<p>{title}</p>',
            live=live,
        )
        self.index.add_child(instance=event)
        if live:
            event.save_revision().publish()
        return event

    def test_index_splits_upcoming_and_past_events(self) -> None:
        """Un evento que ya cerró queda en el pasado, y uno que sigue abierto queda en próximos."""
        now = timezone.now()
        self.make_event(
            title='PyDay viejo',
            slug='pyday-viejo',
            start=now - timedelta(days=10),
            end=now - timedelta(days=9),
        )
        self.make_event(
            title='Taller de ahora',
            slug='taller-de-ahora',
            start=now - timedelta(hours=1),
            end=now + timedelta(hours=2),
            online_url='https://meet.example.com/pyve',
        )
        response = self.client.get('/eventos/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Próximos eventos')
        self.assertContains(response, 'Taller de ahora')
        self.assertContains(response, 'Eventos pasados')
        self.assertContains(response, 'PyDay viejo')
        upcoming = response.content.decode().split('Eventos pasados')[0]
        self.assertIn('Taller de ahora', upcoming)
        self.assertNotIn('PyDay viejo', upcoming)

    def test_event_page_shows_schedule_place_and_talks(self) -> None:
        """La página del evento lista el lugar, el enlace de registro y cada charla."""
        now = timezone.now()
        event = self.make_event(
            title='Meetup',
            slug='meetup',
            start=now + timedelta(days=3),
            end=now + timedelta(days=3, hours=2),
            location='Mérida',
            registration_url='https://example.com/registro',
        )
        EventTalkModel.objects.create(
            event=event,
            title='Cierre',
            speaker_name='Ana Pérez',
            summary='Notas cortas',
            sort_order=0,
        )
        response = self.client.get('/eventos/meetup/')
        self.assertContains(response, 'Mérida')
        self.assertContains(response, 'America/Caracas')
        self.assertContains(response, 'https://example.com/registro')
        self.assertContains(response, 'Cierre')
        self.assertContains(response, 'Ana Pérez')
        self.assertContains(response, 'Notas cortas')

    def test_talk_summary_renders_html_and_duration_only_when_set(self) -> None:
        """El resumen sale como HTML, y la duración solo aparece cuando se llenó."""
        now = timezone.now()
        event = self.make_event(
            title='Charlas',
            slug='charlas',
            start=now + timedelta(days=2),
            end=now + timedelta(days=2, hours=3),
        )
        EventTalkModel.objects.create(
            event=event,
            title='Con formato',
            speaker_name='Luis',
            summary=(
                '<p>Texto con <strong>énfasis</strong> y '
                '<a href="https://docs.python.org/es/3/">un enlace</a>.</p>'
            ),
            duration_minutes=45,
            sort_order=0,
        )
        EventTalkModel.objects.create(
            event=event,
            title='Sin duración',
            speaker_name='María',
            summary='Solo texto',
            sort_order=1,
        )
        response = self.client.get('/eventos/charlas/')
        self.assertContains(response, '<strong>énfasis</strong>')
        self.assertContains(response, 'href="https://docs.python.org/es/3/"')
        self.assertNotContains(response, '&lt;strong&gt;')
        self.assertContains(response, '45 min')
        self.assertContains(response, 'Solo texto')
        body = response.content.decode()
        without_duration = body.split('Sin duración', 1)[1].split('</li>', 1)[0]
        self.assertNotIn('min', without_duration)

        feed = self.client.get('/eventos/feed.ics').content.decode()
        self.assertIn('énfasis', feed)
        self.assertIn('un enlace', feed)
        self.assertNotIn('<strong>', feed)
        self.assertNotIn('<a ', feed)
        self.assertNotIn('&lt;strong&gt;', feed)

    def test_clean_rejects_a_bad_zone_and_an_end_before_the_start(self) -> None:
        """Quien edita no puede guardar un evento que cierra antes de empezar, ni una zona inventada."""
        start = timezone.now()
        event = EventPageModel(
            title='Roto',
            slug='roto',
            start_at=start,
            end_at=start - timedelta(hours=1),
            timezone_name='Not/AZone',
            location='Caracas',
        )
        with self.assertRaises(ValidationError) as caught:
            event.clean()
        self.assertIn('timezone_name', caught.exception.message_dict)
        self.assertIn('end_at', caught.exception.message_dict)

    def test_navigation_lists_the_event_index(self) -> None:
        """La portada enlaza la página viva del hub."""
        response = self.client.get('/')
        self.assertContains(response, 'href="/eventos/"')
        self.assertContains(response, 'Eventos')


class EventCalendarFeedTests(HubSiteTestCase):
    """El endpoint iCal lista los eventos en vivo del idioma activo."""

    def setUp(self) -> None:
        """Agrega el índice de eventos que usan las pruebas del calendario."""
        super().setUp()
        self.index = self.home.add_child(instance=EventIndexPageModel(title='Eventos', slug='eventos'))

    def test_feed_uses_utc_and_skips_drafts(self) -> None:
        """Un evento de mañana en Caracas queda a las 13:00 UTC, y un borrador no entra al archivo."""
        zone = ZoneInfo(key='America/Caracas')
        event = EventPageModel(
            title='PyTatuy, 2019',
            slug='pytatuy-2019',
            start_at=datetime(year=2019, month=9, day=13, hour=9, tzinfo=zone),
            end_at=datetime(year=2019, month=9, day=13, hour=18, tzinfo=zone),
            timezone_name='America/Caracas',
            location='Mérida, Venezuela',
            description='<p>Hola, mundo; segunda línea</p>',
        )
        self.index.add_child(instance=event)
        event.save_revision().publish()
        EventTalkModel.objects.create(event=event, title='Apertura', speaker_name='La comunidad', sort_order=0)
        draft = EventPageModel(
            title='Evento secreto',
            slug='secreto',
            start_at=datetime(year=2030, month=1, day=1, hour=9, tzinfo=zone),
            end_at=datetime(year=2030, month=1, day=1, hour=12, tzinfo=zone),
            timezone_name='America/Caracas',
            location='Caracas',
            live=False,
        )
        self.index.add_child(instance=draft)

        response = self.client.get('/eventos/feed.ics')
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/calendar', response['Content-Type'])
        body = response.content.decode()
        self.assertIn('BEGIN:VCALENDAR', body)
        self.assertIn('SUMMARY:PyTatuy\\, 2019', body)
        self.assertIn('DTSTART:20190913T130000Z', body)
        self.assertIn('DTEND:20190913T220000Z', body)
        self.assertIn('LOCATION:Mérida\\, Venezuela', body)
        self.assertIn('Hola\\, mundo\\; segunda línea', body)
        self.assertIn('Apertura (La comunidad)', body)
        self.assertNotIn('Evento secreto', body)
        self.assertTrue(body.endswith('\r\n'))

    def test_english_feed_lists_only_english_events(self) -> None:
        """El calendario de cada idioma se queda con los eventos de ese idioma."""
        english = Locale.objects.create(language_code='en')
        english_home = self.home.copy_for_translation(locale=english)
        english_home.live = True
        english_home.save()
        english_index = self.index.copy_for_translation(locale=english)
        english_index.live = True
        english_index.save()
        zone = ZoneInfo(key='America/Caracas')
        spanish = EventPageModel(
            title='Solo español',
            slug='solo-espanol',
            start_at=datetime(year=2031, month=5, day=1, hour=9, tzinfo=zone),
            end_at=datetime(year=2031, month=5, day=1, hour=12, tzinfo=zone),
            timezone_name='America/Caracas',
            location='Caracas',
            description='<p>Texto en español</p>',
        )
        self.index.add_child(instance=spanish)
        spanish.save_revision().publish()
        translated = spanish.copy_for_translation(locale=english).specific
        translated.title = 'English only'
        translated.description = '<p>English text</p>'
        translated.save_revision().publish()

        spanish_feed = self.client.get('/eventos/feed.ics').content.decode()
        english_feed = self.client.get('/en/eventos/feed.ics').content.decode()
        self.assertIn('Solo español', spanish_feed)
        self.assertNotIn('English only', spanish_feed)
        self.assertIn('English only', english_feed)
        self.assertNotIn('Solo español', english_feed)

    def test_long_lines_are_folded_on_octet_boundaries(self) -> None:
        """Un resumen largo se dobla sin partir un carácter de varios bytes."""
        folded = EventCalendarBuilder.fold_line(line='SUMMARY:' + ('á' * 80))
        self.assertIn('\r\n ', folded)
        for piece in folded.split('\r\n '):
            self.assertLessEqual(len(piece.encode('utf-8')), 75)


class OrganizerDirectoryTests(HubSiteTestCase):
    """El directorio muestra los perfiles activos del idioma de la página y esconde el resto."""

    def test_page_lists_active_organizers_only(self) -> None:
        """Un perfil inactivo no sale en la página pública."""
        page = self.home.add_child(instance=OrganizersPageModel(title='Organizadores', slug='organizadores'))
        locale = page.locale
        OrganizerModel.objects.create(
            name='Miguel Sanda',
            role='',
            bio='<p>Perfil de la comunidad.</p>',
            github_url='https://github.com/example',
            active=True,
            sort_order=0,
            locale=locale,
        )
        OrganizerModel.objects.create(
            name='Persona inactiva',
            role='Archivo',
            active=False,
            sort_order=1,
            locale=locale,
        )
        response = self.client.get('/organizadores/')
        self.assertContains(response, 'Miguel Sanda')
        self.assertContains(response, 'https://github.com/example')
        self.assertNotContains(response, 'Fundador')
        self.assertNotContains(response, 'Founder')
        self.assertNotContains(response, 'organizer-role')
        self.assertNotContains(response, 'Persona inactiva')


class ResourcesPageTests(HubSiteTestCase):
    """Las categorías de recursos se pintan como grupos de enlaces."""

    def test_categories_render(self) -> None:
        """Un bloque de categoría muestra su título y el enlace que trae adentro."""
        page = ResourcesPageModel(
            title='Recursos',
            slug='recursos',
            intro='<p>Material para empezar.</p>',
            body=[
                (
                    'category',
                    {
                        'heading': 'Aprender Python',
                        'introduction': 'Documentación oficial.',
                        'links': [
                            {
                                'title': 'Tutorial de Python en español',
                                'url': 'https://docs.python.org/es/3/tutorial/',
                                'description': 'El tutorial oficial.',
                            },
                        ],
                    },
                ),
            ],
        )
        self.home.add_child(instance=page)
        page.save_revision().publish()
        response = self.client.get('/recursos/')
        self.assertContains(response, 'Aprender Python')
        self.assertContains(response, 'https://docs.python.org/es/3/tutorial/')
        self.assertContains(response, 'Tutorial de Python en español')


class HubSetupCommandTests(HubSiteTestCase):
    """setup_hub_pages siembra los dos idiomas y se puede correr dos veces."""

    def test_command_creates_pages_events_and_the_profile(self) -> None:
        """El comando publica el hub, los eventos históricos y a Miguel Sanda."""
        output = StringIO()
        call_command('setup_hub_pages', stdout=output)
        text = output.getvalue()
        self.assertIn('Listo.', text)

        about = self.client.get('/acerca/')
        self.assertContains(about, '2 de febrero de 2015')
        self.assertContains(about, 'Encuentro Python')
        self.assertContains(about, 'PyConVE')
        self.assertContains(about, 'Miguel Sanda')
        self.assertContains(about, 'python.org.ve')
        self.assertNotContains(about, 'BORRADOR. Este texto todavía')

        conduct = self.client.get('/codigo-de-conducta/')
        self.assertContains(conduct, 'BORRADOR')
        self.assertContains(conduct, 'conduct@python.org.ve')
        self.assertContains(conduct, 'admin@python.org.ve')
        self.assertContains(conduct, 'Contributor Covenant')
        self.assertNotContains(conduct, 'vosotros')

        contribute = self.client.get('/como-contribuir/')
        self.assertContains(contribute, 'https://github.com/Python-Venezuela/python_org_ve')
        self.assertContains(contribute, 'Proponer una charla')

        governance = self.client.get('/gobernanza/')
        self.assertContains(governance, '17 de agosto de 2026')
        self.assertContains(governance, 'BORRADOR')

        events = self.client.get('/eventos/')
        self.assertContains(events, 'PyTatuy 2019')
        self.assertContains(events, 'Mérida, Venezuela')
        self.assertContains(events, 'PyDay Caracas 2016')
        self.assertContains(events, 'Universidad Central de Venezuela')
        self.assertContains(events, 'href="/eventos/feed.ics"')

        feed = self.client.get('/eventos/feed.ics')
        # Septiembre de 2019 es UTC-4. Abril de 2016 todavía era UTC-4:30.
        self.assertContains(feed, 'DTSTART:20190913T130000Z')
        self.assertContains(feed, 'DTSTART:20160421T133000Z')
        self.assertContains(feed, 'DTEND:20160422T223000Z')

        organizers = self.client.get('/organizadores/')
        self.assertContains(organizers, 'Miguel Sanda')
        self.assertNotContains(organizers, 'Fundador')
        self.assertNotContains(organizers, 'Founder')
        self.assertNotContains(organizers, 'organizer-role')
        english_organizers = self.client.get('/en/organizadores/')
        self.assertContains(english_organizers, 'Miguel Sanda')
        self.assertNotContains(english_organizers, 'Fundador')
        self.assertNotContains(english_organizers, 'Founder')
        self.assertNotContains(english_organizers, 'organizer-role')
        profiles = OrganizerModel.objects.filter(name='Miguel Sanda')
        self.assertEqual(profiles.count(), 2)
        self.assertEqual({profile.role for profile in profiles}, {''})

        resources = self.client.get('/recursos/')
        self.assertContains(resources, 'Tutorial de Python en español')
        self.assertContains(resources, 'https://docs.python.org/es/3/tutorial/')

        home = self.client.get('/')
        self.assertContains(home, 'href="/acerca/"')
        self.assertContains(home, 'href="/codigo-de-conducta/"')
        self.assertContains(home, 'href="/eventos/"')
        self.assertNotContains(home, 'href="/gobernanza/"')
        self.assertNotContains(home, 'href="/organizadores/"')
        self.assertEqual(self.client.get('/gobernanza/').status_code, 200)
        self.assertEqual(self.client.get('/organizadores/').status_code, 200)

        english_about = self.client.get('/en/acerca/')
        self.assertContains(english_about, 'What PyVE is')
        self.assertContains(english_about, '2 February 2015')
        self.assertContains(english_about, 'DRAFT. The community is still talking through this text', count=0)

        english_conduct = self.client.get('/en/codigo-de-conducta/')
        self.assertContains(english_conduct, 'DRAFT')
        self.assertContains(english_conduct, 'conduct@python.org.ve')

        english_events = self.client.get('/en/eventos/')
        self.assertContains(english_events, 'Upcoming events')
        self.assertContains(english_events, 'Past events')
        self.assertContains(english_events, 'PyDay Caracas 2016')
        self.assertContains(english_events, 'Central University of Venezuela')

        page_count = Page.objects.count()
        organizer_count = OrganizerModel.objects.count()
        again = StringIO()
        call_command('setup_hub_pages', stdout=again)
        self.assertEqual(Page.objects.count(), page_count)
        self.assertEqual(OrganizerModel.objects.count(), organizer_count)
        self.assertIn('ya existe', again.getvalue())
