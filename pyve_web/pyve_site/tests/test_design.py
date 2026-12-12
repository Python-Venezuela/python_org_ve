"""Pruebas de render del sistema visual y de los bloques de la portada."""

import json
import re
from datetime import date, datetime, time, timedelta
from tempfile import TemporaryDirectory

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.template.loader import render_to_string
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from wagtail.images import get_image_model
from wagtail.models import Locale, Page, PageViewRestriction, Site

from pyve_web.pyve_site.core.privacy import PrivacyLedger
from pyve_web.pyve_site.models import (
    AboutPageModel,
    EventIndexPageModel,
    EventPageModel,
    PyVEBlogPageModel,
    PyVEBlogPostPageModel,
    PyVEHomePageModel,
)


class PublicSiteMixIn:
    """Crea la portada en español y apunta el sitio por defecto hacia ella."""

    def make_home(self) -> PyVEHomePageModel:
        """Publica una portada en la raíz del sitio por defecto."""
        root = Page.objects.get(id=1)
        home = root.add_child(instance=PyVEHomePageModel(title='Home', slug='home-page'))
        Site.objects.all().delete()
        Site.objects.create(
            hostname='localhost',
            root_page=home,
            is_default_site=True,
            port=80,
        )
        return home


class ComponentRenderingTests(TestCase):
    """Revisa tarjetas y botones reutilizables sin pasar por una página."""

    def test_person_card_shows_the_name_and_role(self) -> None:
        """Una tarjeta de persona, lista para la página de organizadores."""
        html = render_to_string(
            template_name='components/person_card.html',
            context={
                'name': 'Ada',
                'role': 'Organiza encuentros',
                'bio': 'Escribe sobre Python.',
                'url': '/organizadores/ada/',
                'link_label': 'Ver perfil',
            },
        )
        self.assertIn('Ada', html)
        self.assertIn('Organiza encuentros', html)
        self.assertIn('href="/organizadores/ada/"', html)

    def test_event_card_links_to_its_page(self) -> None:
        """Una tarjeta de evento trae la fecha, el lugar y un enlace."""
        html = render_to_string(
            template_name='components/event_card.html',
            context={
                'title': 'Taller de Django',
                'when': '12 de marzo',
                'where': 'En línea',
                'summary': 'Un taller corto.',
                'url': '/eventos/taller/',
                'link_label': 'Ver el taller',
            },
        )
        self.assertIn('Taller de Django', html)
        self.assertIn('12 de marzo', html)
        self.assertIn('href="/eventos/taller/"', html)
        self.assertIn('Ver el taller', html)

    def test_button_can_be_a_link_or_a_submit(self) -> None:
        """El mismo parcial de botón sirve para navegar y para el formulario."""
        link = render_to_string(
            template_name='components/button.html',
            context={'label': 'Leer el blog', 'url': '/blog/', 'variant': 'secondary'},
        )
        submit = render_to_string(
            template_name='components/button.html',
            context={'label': 'Quiero Participar', 'variant': 'primary', 'button_type': 'submit', 'block': 'yes'},
        )
        self.assertIn('href="/blog/"', link)
        self.assertIn('btn-secondary', link)
        self.assertIn('type="submit"', submit)
        self.assertIn('btn-block', submit)


class HomePageDesignTests(PublicSiteMixIn, TestCase):
    """La portada sigue sirviendo antes de que un editor llene el stream, y pinta los bloques después."""

    def setUp(self) -> None:
        """Cada prueba arranca desde la portada por defecto."""
        self.home = self.make_home()

    def test_home_page_does_not_query_once_per_navigation_slot(self) -> None:
        """El encabezado y el pie comparten una sola búsqueda de hijas, no una consulta por enlace."""
        PrivacyLedger.forget()
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(path='/')
        self.assertEqual(response.status_code, 200)
        restriction_queries = [
            query for query in captured if 'wagtailcore_pageviewrestriction' in query['sql']
        ]
        locale_queries = [
            query for query in captured
            if 'FROM "wagtailcore_locale"' in query['sql'] and 'JOIN' not in query['sql']
        ]
        # Una sola lectura de "¿hay páginas privadas?" y el idioma español una sola vez.
        self.assertEqual(len(restriction_queries), 1)
        self.assertLessEqual(len(locale_queries), 2)
        self.assertLess(len(captured), 16)

    def test_base_template_renders_the_theme_toggle_and_head_script(self) -> None:
        """El encabezado cambia el tema, y el script del head lo aplica antes de pintar."""
        response = self.client.get(path='/')
        self.assertContains(response=response, text='data-theme-toggle')
        self.assertContains(response=response, text="localStorage.getItem('pyve-theme')")
        self.assertContains(
            response=response,
            text='<script defer src="/static/pyve_web/bundle/assets/pyve.js"></script>',
        )
        self.assertNotContains(response=response, text='type="module"')
        self.assertContains(response=response, text='aria-pressed="false"')
        self.assertContains(response=response, text='Activar tema oscuro')
        english = self.client.get(path='/en/')
        self.assertContains(response=english, text='Turn on dark theme')
        self.assertContains(response=response, text='bg-background')
        self.assertContains(response=response, text='bg-flag-yellow')

    def test_home_page_offers_the_three_community_channels(self) -> None:
        """WhatsApp va primero y más grande, Telegram después en contorno, y la lista al lado."""
        response = self.client.get(path='/')
        html = response.content.decode()
        escaped_whatsapp = settings.WHATSAPP_GROUP_URL.replace('&', '&amp;')
        escaped_telegram = settings.TELEGRAM_GROUP_URL.replace('&', '&amp;')
        whatsapp = f'href="{escaped_whatsapp}"'
        telegram = f'href="{escaped_telegram}"'
        lista = 'href="/unirse/"'
        self.assertIn(whatsapp, html)
        self.assertIn(telegram, html)
        self.assertLess(html.index(whatsapp), html.index(telegram))
        self.assertLess(html.index(telegram), html.index(lista))
        section = html.split('id="como-sumarte"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        self.assertLess(section.index(whatsapp), section.index(telegram))
        self.assertLess(section.index(telegram), section.index('id="lista"'))
        self.assertIn('icon-whatsapp', section)
        self.assertIn('icon-telegram', section)
        self.assertIn('icon-mail', section)
        self.assertContains(response=response, text='target="_blank"')
        self.assertContains(response=response, text='rel="noopener noreferrer"')
        self.assertContains(response=response, text='Únete en WhatsApp')
        self.assertContains(response=response, text='Únete en Telegram')
        self.assertContains(response=response, text='Apúntate a la lista')
        self.assertContains(response=response, text='id="lista"')
        self.assertContains(response=response, text='name="email"')
        self.assertContains(
            response=response,
            text=(
                'channel-actions flex w-full flex-col gap-3 sm:w-auto sm:flex-row '
                'sm:items-center [&>.btn]:w-full sm:[&>.btn]:w-auto'
            ),
        )
        rows = html.split('class="channel-actions')[1:]
        self.assertEqual(len(rows), 2)
        for row in rows:
            group = row.split('</div>', maxsplit=1)[0]
            self.assertLess(group.index('Comunidad principal'), group.index('Comunidad original'))
            self.assertLess(group.index('Comunidad original'), group.index('Apúntate a la lista'))
            self.assertLess(group.index('icon-whatsapp'), group.index('icon-telegram'))
            self.assertLess(group.index('icon-telegram'), group.index('icon-mail'))
            self.assertIn('btn btn-primary btn-lg', group)
            self.assertIn('btn btn-secondary btn-sm', group)
            for retired in ('histórico', 'historico', 'legacy', 'archived'):
                self.assertNotIn(retired, group.lower())
        whatsapp_pulse = 'class="btn btn-primary btn-lg animate__animated animate__pulse animate__delay-1s"'
        list_pulse = 'class="btn btn-primary animate__animated animate__pulse animate__delay-1s"'
        self.assertEqual(html.count(whatsapp_pulse), 1)
        self.assertEqual(html.count(list_pulse), 1)
        self.assertContains(response=response, text=f'{list_pulse} href="/unirse/"')
        self.assertNotContains(response=response, text='href="#lista"')
        self.assertNotContains(response=response, text='btn-secondary btn-sm animate__')
        self.assertNotContains(response=response, text='animate__infinite')
        english = self.client.get(path='/en/')
        english_html = english.content.decode()
        self.assertContains(response=english, text='Join on WhatsApp')
        self.assertContains(response=english, text='Join on Telegram')
        self.assertContains(response=english, text='Sign up for the list')
        self.assertContains(response=english, text='Main community')
        self.assertContains(response=english, text='Original community')
        self.assertContains(response=english, text=f'href="{escaped_whatsapp}"')
        self.assertContains(response=english, text=f'href="{escaped_telegram}"')
        for row in english_html.split('class="channel-actions')[1:]:
            group = row.split('</div>', maxsplit=1)[0]
            self.assertLess(group.index('Main community'), group.index('Original community'))
            self.assertLess(group.index('Original community'), group.index('Sign up for the list'))

    def test_home_page_asks_for_a_github_star_without_a_count(self) -> None:
        """La portada dice que el código es abierto y enlaza el repositorio, sin contar estrellas."""
        response = self.client.get(path='/')
        html = response.content.decode()
        repo = 'https://github.com/Python-Venezuela/python_org_ve'
        link = f'href="{repo}" target="_blank" rel="noopener noreferrer"'
        button = f'class="btn btn-secondary" {link}'
        fact = 'El código de esta página es abierto y está en el repositorio de GitHub.'
        self.assertEqual(html.count(button), 2)
        self.assertEqual(html.count(fact), 2)
        self.assertEqual(html.count('Danos una estrella en GitHub'), 2)
        self.assertEqual(html.count('icon-star'), 2)
        self.assertEqual(html.count('class="callout github-star mt-6"'), 2)
        self.assertNotIn('https://github.com/pyve', html)
        for marker in (
            'shields.io',
            'ghbtns',
            'buttons.github.io',
            'data-show-count',
            'stargazers',
            'api.github.com',
            'github-button',
        ):
            self.assertNotIn(marker, html)
        for row in html.split('class="channel-actions')[1:]:
            group = row.split('</div>', maxsplit=1)[0]
            self.assertNotIn('python_org_ve', group)
            self.assertNotIn('Danos una estrella', group)
            self.assertNotIn('icon-star', group)
        whatsapp = f'href="{settings.WHATSAPP_GROUP_URL.replace("&", "&amp;")}"'
        self.assertLess(html.index(whatsapp), html.index(link))
        english = self.client.get(path='/en/')
        english_html = english.content.decode()
        self.assertEqual(english_html.count('Give us a star on GitHub'), 2)
        self.assertEqual(
            english_html.count("This page's code is open and lives in the GitHub repository."),
            2,
        )
        self.assertEqual(english_html.count(button), 2)
        self.assertNotIn(fact, english_html)

    def test_whatsapp_link_follows_the_setting(self) -> None:
        """El enlace de la portada es el de WHATSAPP_GROUP_URL, no uno pegado en la plantilla."""
        custom = 'https://chat.whatsapp.com/enlace-de-prueba'
        with override_settings(WHATSAPP_GROUP_URL=custom):
            response = self.client.get(path='/')
        self.assertContains(response=response, text=f'href="{custom}"')
        self.assertNotContains(response=response, text='CI73RpI4SOO0NoPU5jjXZN')

    def test_empty_whatsapp_setting_hides_the_home_link(self) -> None:
        """Sin invitación, la portada no deja un enlace vacío al grupo."""
        with override_settings(WHATSAPP_GROUP_URL=''):
            response = self.client.get(path='/')
        self.assertNotContains(response=response, text='chat.whatsapp.com')
        self.assertNotContains(response=response, text='icon-whatsapp')
        self.assertContains(response=response, text='Únete en Telegram')
        self.assertContains(response=response, text='Apúntate a la lista')

    def test_telegram_link_follows_the_setting(self) -> None:
        """El enlace de Telegram es el de TELEGRAM_GROUP_URL, no uno pegado en la plantilla."""
        custom = 'https://t.me/enlace-de-prueba'
        with override_settings(TELEGRAM_GROUP_URL=custom):
            response = self.client.get(path='/')
        self.assertContains(response=response, text=f'href="{custom}"')
        self.assertNotContains(response=response, text='https://t.me/python_venezuela')

    def test_empty_telegram_setting_hides_the_home_link(self) -> None:
        """Sin invitación, la portada no deja un enlace vacío a Telegram."""
        with override_settings(TELEGRAM_GROUP_URL=''):
            response = self.client.get(path='/')
        self.assertNotContains(response=response, text='t.me/')
        self.assertNotContains(response=response, text='Únete en Telegram')
        self.assertContains(response=response, text='Únete en WhatsApp')
        self.assertContains(response=response, text='Apúntate a la lista')

    def test_home_is_a_call_to_join(self) -> None:
        """La portada nombra a Python Venezuela y no el texto de una comunidad ya en marcha."""
        response = self.client.get(path='/')
        self.assertContains(response=response, text='<h1 class="hero-title">Python Venezuela</h1>')
        self.assertContains(
            response=response,
            text=(
                'En 2026 estamos uniendo esfuerzos para reunir a quienes programan en Python '
                'en Venezuela y en cualquier parte del mundo. La idea es compartir lo que aprendemos, '
                'ayudarnos y mantenernos en contacto. Si quieres ser parte, únete en WhatsApp, '
                'en Telegram o apúntate a la lista.'
            ),
        )
        self.assertContains(response=response, text='Convocatoria')
        self.assertContains(response=response, text='pyve_web/brand/seal-navy.svg')
        self.assertContains(response=response, text='pyve_web/brand/seal-white.svg')
        self.assertContains(response=response, text='alt="Sello de Python Venezuela"')
        self.assertContains(response=response, text='width="256"')
        self.assertContains(response=response, text='height="256"')
        self.assertContains(response=response, text='class="hero-seal" data-aos="fade-up"')
        self.assertContains(response=response, text='Únete en WhatsApp')
        self.assertContains(response=response, text='Únete en Telegram')
        self.assertNotContains(response=response, text='estructura formal')
        self.assertNotContains(response=response, text='Si prefieres avisos por correo')
        self.assertContains(response=response, text='Qué está pasando')
        self.assertContains(response=response, text='Cómo sumarte')
        self.assertContains(response=response, text='De dónde viene esto')
        self.assertContains(response=response, text='class="btn btn-secondary" href="/legado/"')
        self.assertContains(response=response, text='Ver el legado de PyVE')
        self.assertContains(response=response, text='Preguntas frecuentes')
        self.assertContains(response=response, text='¿Ya hay una fundación o un comité?')
        self.assertContains(response=response, text='Súmate')
        self.assertContains(response=response, text='Si quieres ser parte de reconstruir Python Venezuela')
        self.assertNotContains(response=response, text='te late')
        self.assertContains(response=response, text='admin@python.org.ve')
        self.assertContains(response=response, text='id="lista"')
        self.assertContains(response=response, text='name="email"')
        self.assertContains(response=response, text='field-control')
        self.assertContains(response=response, text='value="home-page"')
        self.assertContains(
            response=response,
            text='Usamos tu correo solo para avisos de la comunidad. Puedes salir de la lista cuando quieras.',
        )
        self.assertContains(response=response, text='animate__fadeIn')
        self.assertContains(response=response, text='data-aos="fade-up"')
        self.assertNotContains(response=response, text='Del blog')
        self.assertNotContains(response=response, text='Hay quienes estuvieron en esa primera etapa')
        for retired in (
            'Python Venezuela sigue adelante',
            'La comunidad pythonista venezolana está viva',
            'Esto no es una página de espera',
            'Próxima fecha por anunciar',
            'Calendario en preparación',
            'Ver encuentros',
            'Escribir a la comunidad',
            'Comunidad en marcha',
            'Blog, encuentros y convocatorias',
            'Quiero Participar',
            'Lo que la comunidad ha publicado',
            'El blog está en pie',
            'href="/gobernanza/"',
            'href="/organizadores/"',
        ):
            self.assertNotContains(response=response, text=retired)
        self.assertNotContains(response=response, text='unpkg.com')
        self.assertNotContains(response=response, text='cdnjs.cloudflare.com')
        self.assertContains(response=response, text='Inicio')
        self.assertNotContains(response=response, text='href="/codigo-de-conducta/"')
        self.assertNotContains(response=response, text='guacamaya_video.mp4')
        self.assertNotContains(response=response, text='<video')
        self.assertNotContains(response=response, text='bootstrap')
        self.assertNotContains(response=response, text='cdn.jsdelivr.net')
        self.assertContains(response=response, text='fonts.googleapis.com')
        self.assertContains(response=response, text='fonts.gstatic.com')
        self.assertContains(response=response, text='/static/pyve_web/bundle/assets/pyve.css')
        self.assertContains(response=response, text='/static/pyve_web/bundle/assets/pyve.js')
        self.assertNotContains(response=response, text='/static/pyve_web/css/pyve_web.css')

    def test_saved_home_body_cannot_bring_the_old_copy_back(self) -> None:
        """Un stream guardado en Wagtail no reemplaza la convocatoria."""
        self.home.body = [
            (
                'hero',
                {
                    'eyebrow': 'Comunidad en marcha',
                    'title': 'Python Venezuela sigue adelante',
                    'text': 'La comunidad pythonista venezolana está viva.',
                    'anchor': 'arriba',
                    'links': [{'label': 'Ver encuentros', 'url': '#encuentros'}],
                },
            ),
            (
                'stats_callout',
                {
                    'eyebrow': '',
                    'title': 'Cifras del bloque',
                    'text': 'Esto no es una página de espera.',
                    'anchor': '',
                    'stats': [{'value': 'En marcha', 'label': 'Blog, encuentros y convocatorias', 'detail': ''}],
                },
            ),
            (
                'call_to_action',
                {
                    'eyebrow': '',
                    'title': 'Próxima fecha por anunciar',
                    'text': 'Calendario en preparación',
                    'button_label': 'Escribir a la comunidad',
                    'button_url': 'mailto:admin@python.org.ve',
                    'anchor': '',
                },
            ),
        ]
        self.home.search_description = 'Comunidad de Python en Venezuela. Únete para aprender.'
        self.home.save()

        response = self.client.get(path='/')
        self.assertContains(response=response, text='<h1 class="hero-title">Python Venezuela</h1>')
        self.assertContains(
            response=response,
            text=(
                'En 2026 estamos uniendo esfuerzos para reunir a quienes programan en Python '
                'en Venezuela y en el exterior. Únete en WhatsApp, en Telegram o en la lista.'
            ),
        )
        self.assertNotContains(response=response, text='Python Venezuela sigue adelante')
        self.assertNotContains(response=response, text='Cifras del bloque')
        self.assertNotContains(response=response, text='Próxima fecha por anunciar')
        self.assertNotContains(response=response, text='autoplay')

    def test_published_hub_page_joins_the_community_menu(self) -> None:
        """Una página del hub publicada entra a Comunidad con su título y su URL."""
        self.home.add_child(instance=AboutPageModel(title='Quiénes somos', slug='acerca'))
        response = self.client.get(path='/')
        self.assertContains(response=response, text='href="/acerca/"')
        self.assertContains(response=response, text='Quiénes somos')

    def test_a_page_left_out_of_menus_stays_out(self) -> None:
        """Si el editor apaga «Mostrar en menús», esa página no sale en Comunidad."""
        self.home.add_child(instance=AboutPageModel(title='Quiénes somos', slug='acerca', show_in_menus=False))
        response = self.client.get(path='/')
        self.assertNotContains(response=response, text='href="/acerca/"')
        self.assertNotContains(response=response, text='Quiénes somos')

    def test_compiled_stylesheet_includes_the_design_system(self) -> None:
        """La hoja compilada sigue definiendo los componentes compartidos."""
        css_path = settings.BASE_DIR / 'pyve_web' / 'static' / 'pyve_web' / 'bundle' / 'assets' / 'pyve.css'
        css = css_path.read_text(encoding='utf-8')
        script = (css_path.parent / 'pyve.js').read_text(encoding='utf-8')
        package = json.loads((settings.BASE_DIR / 'pyve_styles' / 'package.json').read_text(encoding='utf-8'))
        self.assertEqual(package['dependencies']['animate.css'], '4.1.1')
        self.assertEqual(package['dependencies']['aos'], '2.3.4')
        self.assertIn('.btn-primary', css)
        self.assertIn('.btn-lg', css)
        self.assertIn('.btn-sm', css)
        self.assertIn('.btn-caption', css)
        self.assertIn('.channel-actions', css)
        self.assertIn('.join-mark', css)
        self.assertIn('--background', css)
        self.assertIn('bg-background', css)
        self.assertIn('prefers-reduced-motion', css)
        self.assertIn('[data-aos]', css)
        self.assertIn('animate__fadeIn', css)
        self.assertIn('.btn.animate__pulse{--animate-duration:1.15s}', css)
        self.assertNotIn('cdn.jsdelivr.net', css)
        self.assertNotIn('unpkg.com', css)
        self.assertIn('prefers-reduced-motion', script)
        self.assertNotIn('import ', script)
        self.assertNotIn('export ', script)
        self.assertNotIn('cdn.jsdelivr.net', script)
        self.assertNotIn('unpkg.com', script)


class HomeUpcomingEventTests(PublicSiteMixIn, TestCase):
    """«Qué está pasando» deja el texto fijo y, debajo, los publicados de hoy en adelante."""

    FALLBACK = 'No vamos a adelantar una junta, un calendario ni un congreso que todavía no existen.'

    def setUp(self) -> None:
        """Publica la portada y el índice donde viven los eventos."""
        self.home = self.make_home()
        self.index = self.home.add_child(instance=EventIndexPageModel(title='Eventos', slug='eventos'))

    def make_event(
        self,
        *,
        title: str,
        slug: str,
        start: datetime,
        end: datetime | None = None,
        live: bool = True,
        location: str = 'Caracas',
        meeting_link: str = '',
        youtube_url: str = '',
        notes: str = '',
        description: str = '',
        featured_image=None,
    ) -> EventPageModel:
        """Crea un evento bajo el índice. Si live es falso, se queda en borrador."""
        event = EventPageModel(
            title=title,
            slug=slug,
            start_at=start,
            end_at=end or (start + timedelta(hours=2)),
            timezone_name=EventPageModel.DEFAULT_TIMEZONE,
            location=location,
            meeting_link=meeting_link,
            youtube_url=youtube_url,
            notes=notes,
            description=description or f'<p>{title}</p>',
            featured_image=featured_image,
            live=live,
        )
        self.index.add_child(instance=event)
        if live:
            event.save_revision().publish()
        return event

    def start_of_today(self) -> datetime:
        """Medianoche de hoy, en la zona del sitio, igual que la portada."""
        midnight = datetime.combine(timezone.localdate(), time.min)
        return timezone.make_aware(value=midnight)

    def test_upcoming_events_show_soonest_first(self) -> None:
        """Los publicados de hoy en adelante salen debajo del texto, el más próximo primero."""
        today = self.start_of_today()
        self.make_event(title='Evento de ayer', slug='evento-de-ayer', start=today - timedelta(hours=3))
        self.make_event(
            title='Sigue abierto desde ayer',
            slug='sigue-abierto',
            start=today - timedelta(days=1),
            end=today + timedelta(days=2),
        )
        self.make_event(
            title='Evento en borrador',
            slug='evento-en-borrador',
            start=today + timedelta(days=1),
            live=False,
        )
        self.make_event(title='Evento de pasado mañana', slug='pasado-manana', start=today + timedelta(days=2))
        self.make_event(title='Evento de hoy', slug='evento-de-hoy', start=today, location='Sala de Caracas')
        self.make_event(title='Evento de mañana', slug='evento-de-manana', start=today + timedelta(days=1))
        self.make_event(title='Evento que no cabe', slug='no-cabe', start=today + timedelta(days=9))

        response = self.client.get(path='/')
        html = response.content.decode()
        section = html.split('id="que-esta-pasando"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        self.assertEqual(response.status_code, 200)
        self.assertLess(section.index('Evento de hoy'), section.index('Evento de mañana'))
        self.assertLess(section.index('Evento de mañana'), section.index('Evento de pasado mañana'))
        self.assertIn('Sala de Caracas', section)
        self.assertIn('href="/eventos/evento-de-hoy/"', section)
        self.assertIn('Ver detalle', section)
        self.assertIn('America/Caracas', section)
        for absent in ('Evento de ayer', 'Sigue abierto desde ayer', 'Evento en borrador', 'Evento que no cabe'):
            self.assertNotIn(absent, section)
        self.assertIn('Python Venezuela existió durante años', section)
        self.assertLess(section.index(self.FALLBACK), section.index('Evento de hoy'))
        self.assertContains(response=response, text='<h1 class="hero-title">Python Venezuela</h1>')
        self.assertContains(response=response, text='Únete en WhatsApp')
        self.assertContains(response=response, text='Cómo sumarte')

    def test_past_and_draft_events_leave_the_static_copy(self) -> None:
        """Sin un evento de hoy en adelante y publicado, se queda el texto fijo."""
        today = self.start_of_today()
        self.make_event(title='Evento de ayer', slug='evento-de-ayer', start=today - timedelta(days=2))
        self.make_event(
            title='Evento en borrador',
            slug='evento-en-borrador',
            start=today + timedelta(days=3),
            live=False,
        )
        response = self.client.get(path='/')
        self.assertContains(response=response, text='Qué está pasando')
        self.assertContains(response=response, text=self.FALLBACK)
        self.assertContains(response=response, text='Python Venezuela existió durante años')
        self.assertNotContains(response=response, text='Evento en borrador')
        html = response.content.decode()
        upcoming = html.split('id="que-esta-pasando"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        past = html.split('id="eventos-pasados"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        self.assertIn(self.FALLBACK, upcoming)
        self.assertNotIn('Evento de ayer', upcoming)
        self.assertIn('Eventos pasados', past)
        self.assertIn('Evento de ayer', past)

    def test_static_copy_shows_when_there_are_no_events(self) -> None:
        """La portada sin eventos sigue con el texto de la convocatoria."""
        response = self.client.get(path='/')
        self.assertContains(response=response, text='id="que-esta-pasando"')
        self.assertContains(response=response, text=self.FALLBACK)
        self.assertNotContains(response=response, text='class="event-card')
        self.assertNotContains(response=response, text='Eventos pasados')
        panel_fields = [panel.field_name for panel in PyVEHomePageModel.content_panels if hasattr(panel, 'field_name')]
        self.assertIn('upcoming_event_count', panel_fields)
        self.assertIn('past_event_count', panel_fields)
        self.assertNotIn('body', panel_fields)

    def test_a_private_event_does_not_replace_the_copy(self) -> None:
        """Un evento con clave no es público, así que no sale en la portada."""
        today = self.start_of_today()
        private = self.make_event(title='Evento privado', slug='evento-privado', start=today + timedelta(days=1))
        PageViewRestriction.objects.create(page=private, restriction_type='login')
        response = self.client.get(path='/')
        self.assertContains(response=response, text=self.FALLBACK)
        self.assertNotContains(response=response, text='Evento privado')

    def test_the_count_on_the_home_page_is_the_limit(self) -> None:
        """El número que se edita en Wagtail es el tope. Cero deja el texto fijo."""
        today = self.start_of_today()
        self.make_event(title='El primero', slug='el-primero', start=today)
        self.make_event(title='El segundo', slug='el-segundo', start=today + timedelta(days=1))
        self.home.upcoming_event_count = 1
        self.home.save()

        one = self.client.get(path='/')
        self.assertContains(response=one, text='El primero')
        self.assertNotContains(response=one, text='El segundo')

        self.home.upcoming_event_count = 0
        self.home.save()
        none = self.client.get(path='/')
        self.assertContains(response=none, text=self.FALLBACK)
        self.assertNotContains(response=none, text='El primero')

    def test_each_language_lists_its_own_events(self) -> None:
        """La portada en español y la de inglés no se mezclan los eventos."""
        english = Locale.objects.create(language_code='en')
        english_home = self.home.copy_for_translation(locale=english)
        english_home.live = True
        english_home.save()
        english_index = self.index.copy_for_translation(locale=english)
        english_index.live = True
        english_index.save()

        today = self.start_of_today()
        shared = self.make_event(title='Taller en Caracas', slug='taller-en-caracas', start=today + timedelta(days=2))
        self.make_event(title='Solo en español', slug='solo-en-espanol', start=today + timedelta(days=4))
        translated = shared.copy_for_translation(locale=english).specific
        translated.title = 'Workshop in Caracas'
        translated.description = '<p>Workshop in Caracas</p>'
        translated.save_revision().publish()

        spanish = self.client.get(path='/')
        self.assertContains(response=spanish, text='Taller en Caracas')
        self.assertContains(response=spanish, text='Solo en español')
        self.assertNotContains(response=spanish, text='Workshop in Caracas')
        spanish_html = spanish.content.decode()
        spanish_section = spanish_html.split('id="que-esta-pasando"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        self.assertLess(spanish_section.index(self.FALLBACK), spanish_section.index('Taller en Caracas'))

        english_page = self.client.get(path='/en/')
        self.assertContains(response=english_page, text='Workshop in Caracas')
        self.assertContains(response=english_page, text='href="/en/eventos/taller-en-caracas/"')
        self.assertNotContains(response=english_page, text='Taller en Caracas')
        self.assertNotContains(response=english_page, text='Solo en español')
        english_html = english_page.content.decode()
        english_section = english_html.split('id="que-esta-pasando"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        intro = 'Python Venezuela existed for years'
        self.assertLess(english_section.index(intro), english_section.index('Workshop in Caracas'))

    def test_query_count_stays_under_the_limit_and_does_not_grow_per_event(self) -> None:
        """Una tarjeta y tres tarjetas cuestan las mismas consultas, y siguen siendo menos de 16."""
        today = self.start_of_today()
        self.make_event(title='Evento 0', slug='evento-0', start=today)
        self.client.get(path='/')
        PrivacyLedger.forget()
        with CaptureQueriesContext(connection) as one:
            self.client.get(path='/')
        self.make_event(title='Evento 1', slug='evento-1', start=today + timedelta(days=1))
        self.make_event(title='Evento 2', slug='evento-2', start=today + timedelta(days=2))
        PrivacyLedger.forget()
        with CaptureQueriesContext(connection) as three:
            response = self.client.get(path='/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response=response, text='Evento 0')
        self.assertContains(response=response, text='Evento 2')
        self.assertLess(len(three), 16)
        self.assertEqual(len(one), len(three))

    def test_past_events_show_newest_first_and_stay_capped(self) -> None:
        """Los que ya empezaron salen del más reciente al más viejo, hasta el tope."""
        today = self.start_of_today()
        self.make_event(title='Hace cinco', slug='hace-cinco', start=today - timedelta(days=10))
        self.make_event(title='Hace cuatro', slug='hace-cuatro', start=today - timedelta(days=8))
        self.make_event(title='Hace tres', slug='hace-tres', start=today - timedelta(days=6))
        self.make_event(title='Hace dos', slug='hace-dos', start=today - timedelta(days=4))
        self.make_event(title='Hace uno', slug='hace-uno', start=today - timedelta(days=1))
        self.make_event(title='El que viene', slug='el-que-viene', start=today + timedelta(days=1))
        self.make_event(title='Borrador viejo', slug='borrador-viejo', start=today - timedelta(days=3), live=False)
        private = self.make_event(title='Privado viejo', slug='privado-viejo', start=today - timedelta(hours=5))
        PageViewRestriction.objects.create(page=private, restriction_type='login')

        response = self.client.get(path='/')
        html = response.content.decode()
        past = html.split('id="eventos-pasados"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        upcoming = html.split('id="que-esta-pasando"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        self.assertLess(past.index('Hace uno'), past.index('Hace dos'))
        self.assertLess(past.index('Hace dos'), past.index('Hace tres'))
        self.assertLess(past.index('Hace tres'), past.index('Hace cuatro'))
        for absent in ('Hace cinco', 'El que viene', 'Borrador viejo', 'Privado viejo'):
            self.assertNotIn(absent, past)
        self.assertIn('El que viene', upcoming)
        self.assertNotIn('Hace uno', upcoming)
        self.assertIn('href="/eventos/hace-uno/"', past)
        self.assertLess(html.index('id="que-esta-pasando"'), html.index('id="eventos-pasados"'))

    def test_past_section_stays_hidden_without_past_events(self) -> None:
        """Sin eventos anteriores, no queda ni el título de esa sección."""
        today = self.start_of_today()
        self.make_event(title='El que viene', slug='el-que-viene', start=today + timedelta(days=2))
        response = self.client.get(path='/')
        self.assertContains(response=response, text='El que viene')
        self.assertNotContains(response=response, text='id="eventos-pasados"')
        self.assertNotContains(response=response, text='Eventos pasados')

    def test_zero_past_count_hides_the_section(self) -> None:
        """Cero en el admin esconde los pasados aunque existan."""
        today = self.start_of_today()
        self.make_event(title='Hace uno', slug='hace-uno', start=today - timedelta(days=1))
        self.home.past_event_count = 0
        self.home.save()
        response = self.client.get(path='/')
        self.assertContains(response=response, text=self.FALLBACK)
        self.assertNotContains(response=response, text='id="eventos-pasados"')
        self.assertNotContains(response=response, text='Hace uno')

    def test_each_language_lists_its_own_past_events(self) -> None:
        """Un evento pasado en español no sale en la portada en inglés, y al revés."""
        english = Locale.objects.create(language_code='en')
        english_home = self.home.copy_for_translation(locale=english)
        english_home.live = True
        english_home.save()
        english_index = self.index.copy_for_translation(locale=english)
        english_index.live = True
        english_index.save()

        today = self.start_of_today()
        shared = self.make_event(title='PyDay viejo', slug='pyday-viejo', start=today - timedelta(days=3))
        translated = shared.copy_for_translation(locale=english).specific
        translated.title = 'Old PyDay'
        translated.description = '<p>Old PyDay</p>'
        translated.save_revision().publish()

        spanish = self.client.get(path='/')
        self.assertContains(response=spanish, text='PyDay viejo')
        self.assertNotContains(response=spanish, text='Old PyDay')
        english_page = self.client.get(path='/en/')
        self.assertContains(response=english_page, text='Old PyDay')
        self.assertContains(response=english_page, text='Past events')
        self.assertNotContains(response=english_page, text='PyDay viejo')

    def test_past_events_do_not_add_a_query_per_card(self) -> None:
        """Una ficha pasada y cuatro cuestan las mismas consultas, y la portada sigue bajo 16."""
        today = self.start_of_today()
        self.make_event(title='Pasado 0', slug='pasado-0', start=today - timedelta(days=1))
        self.client.get(path='/')
        PrivacyLedger.forget()
        with CaptureQueriesContext(connection) as one:
            self.client.get(path='/')
        for number in range(1, 4):
            self.make_event(
                title=f'Pasado {number}',
                slug=f'pasado-{number}',
                start=today - timedelta(days=number + 1),
            )
        PrivacyLedger.forget()
        with CaptureQueriesContext(connection) as four:
            response = self.client.get(path='/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response=response, text='Pasado 0')
        self.assertContains(response=response, text='Pasado 3')
        self.assertLess(len(four), 16)
        self.assertEqual(len(one), len(four))

    def json_ld(self, response, kind: str) -> dict:
        """Lee el bloque JSON-LD del tipo pedido."""
        scripts = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>',
            response.content.decode(),
            flags=re.S,
        )
        for script in scripts:
            data = json.loads(script)
            if data.get('@type') == kind:
                return data
        self.fail(f'No apareció un JSON-LD {kind}')

    def test_meeting_link_shows_through_the_event_day(self) -> None:
        """La reunión se ve antes y el mismo día, en la tarjeta y en la ficha, y después no."""
        today = self.start_of_today()
        link = 'https://meet.google.com/pyve-reunion'
        coming = self.make_event(
            title='Evento de mañana',
            slug='evento-de-manana',
            start=today + timedelta(days=1),
            meeting_link=link,
        )
        same_day = self.make_event(
            title='Evento de hoy',
            slug='evento-de-hoy',
            start=today + timedelta(hours=18),
            meeting_link=link,
        )
        gone = self.make_event(
            title='Evento de ayer',
            slug='evento-de-ayer',
            start=today - timedelta(days=1),
            meeting_link=link,
            youtube_url='https://www.youtube.com/watch?v=abcdefghijk',
        )
        home = self.client.get(path='/')
        html = home.content.decode()
        upcoming = html.split('id="que-esta-pasando"', maxsplit=1)[1].split('id="eventos-pasados"', maxsplit=1)[0]
        past = html.split('id="eventos-pasados"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        self.assertIn(link, upcoming)
        self.assertIn('Unirse a la reunión', upcoming)
        self.assertNotIn(link, past)
        self.assertIn('Ver la grabación', past)
        self.assertIn('youtube-nocookie.com/embed/abcdefghijk', self.client.get(path=gone.url).content.decode())
        today_page = self.client.get(path=same_day.url)
        self.assertContains(response=today_page, text=link)
        self.assertContains(response=today_page, text='Unirse a la reunión')
        self.assertNotContains(response=today_page, text='youtube-nocookie.com')
        tomorrow_page = self.client.get(path=coming.url)
        self.assertContains(response=tomorrow_page, text='Unirse a la reunión')
        self.assertNotContains(response=tomorrow_page, text='Ver la grabación')

    def test_recording_and_notes_show_only_after_the_event(self) -> None:
        """La grabación y el resumen salen cuando el día ya pasó, y el resumen vacío no."""
        today = self.start_of_today()
        notes = '<p>Quedó en verse el sábado.</p><h2>Decisiones</h2><blockquote>Seguimos.</blockquote>'
        past = self.make_event(
            title='Charla vieja',
            slug='charla-vieja',
            start=today - timedelta(days=2),
            youtube_url='https://youtu.be/abcdefghijk',
            notes=notes,
        )
        empty = self.make_event(
            title='Charla sin notas',
            slug='charla-sin-notas',
            start=today - timedelta(days=4),
            youtube_url='https://ejemplo.test/grabacion',
        )
        future = self.make_event(
            title='Charla que viene',
            slug='charla-que-viene',
            start=today + timedelta(days=3),
            youtube_url='https://www.youtube.com/watch?v=abcdefghijk',
            notes=notes,
        )
        past_page = self.client.get(path=past.url)
        self.assertContains(response=past_page, text='Resumen del evento')
        self.assertContains(response=past_page, text='Quedó en verse el sábado.')
        self.assertContains(response=past_page, text='Decisiones')
        self.assertContains(response=past_page, text='youtube-nocookie.com/embed/abcdefghijk')
        self.assertNotContains(response=past_page, text='Unirse a la reunión')
        bare = self.client.get(path=empty.url)
        self.assertContains(response=bare, text='href="https://ejemplo.test/grabacion"')
        self.assertContains(response=bare, text='Ver la grabación')
        self.assertNotContains(response=bare, text='youtube-nocookie.com')
        self.assertNotContains(response=bare, text='Resumen del evento')
        ahead = self.client.get(path=future.url)
        self.assertNotContains(response=ahead, text='Resumen del evento')
        self.assertNotContains(response=ahead, text='Ver la grabación')
        self.assertNotContains(response=ahead, text='Quedó en verse el sábado.')

    def test_event_page_head_describes_the_event(self) -> None:
        """El head usa el título y el intro, y el JSON-LD trae nombre, inicio y URL."""
        today = self.start_of_today()
        event = self.make_event(
            title='Taller de Django',
            slug='taller-de-django',
            start=today + timedelta(days=2),
            location='Caracas',
            meeting_link='https://meet.google.com/pyve-taller',
            description='<p>Un taller corto sobre Django.</p>',
        )
        response = self.client.get(path=event.url)
        canonical = event.get_full_url()
        self.assertContains(response=response, text='<title>Taller de Django</title>', html=True)
        self.assertContains(response=response, text='content="Un taller corto sobre Django."')
        self.assertContains(response=response, text=f'<link rel="canonical" href="{canonical}">', html=True)
        self.assertContains(
            response=response,
            text='<meta property="og:locale" content="es">',
            html=True,
        )
        self.assertContains(
            response=response,
            text='<meta name="twitter:card" content="summary_large_image">',
            html=True,
        )
        self.assertContains(
            response=response,
            text='<meta property="og:image" content="http://localhost/static/pyve_web/brand/og.png">',
            html=True,
        )
        data = self.json_ld(response=response, kind='Event')
        self.assertEqual(data['name'], 'Taller de Django')
        self.assertEqual(datetime.fromisoformat(data['startDate']), event.start_at)
        self.assertEqual(data['url'], canonical)
        self.assertEqual(data['eventAttendanceMode'], 'https://schema.org/MixedEventAttendanceMode')
        self.assertEqual(data['organizer']['name'], 'Python Venezuela')

        event.seo_title = 'Título para buscadores'
        event.search_description = 'Descripción editorial del taller.'
        event.save()
        edited = self.client.get(path=event.url)
        self.assertContains(response=edited, text='<title>Título para buscadores</title>', html=True)
        self.assertContains(response=edited, text='content="Descripción editorial del taller."')
        self.assertNotContains(response=edited, text='content="Un taller corto sobre Django."')

    def test_cards_and_the_event_page_work_with_and_without_a_photo(self) -> None:
        """Con foto se ve el recorte. Sin foto queda el fondo de la marca."""
        today = self.start_of_today()
        plain = self.make_event(title='Sin foto', slug='sin-foto', start=today + timedelta(days=1))
        bare_home = self.client.get(path='/')
        bare_page = self.client.get(path=plain.url)
        self.assertContains(response=bare_home, text='event-cover-empty')
        self.assertContains(response=bare_page, text='event-hero-empty')
        self.assertContains(response=bare_home, text='<time class="event-badge"')
        image_bytes = (settings.PROJECT_DIR / 'static/pyve_web/brand/icon-navy.png').read_bytes()
        with TemporaryDirectory(dir=settings.BASE_DIR) as media_root, override_settings(MEDIA_ROOT=media_root):
            image = get_image_model().objects.create(
                title='Afiche del taller',
                file=SimpleUploadedFile(name='afiche.png', content=image_bytes, content_type='image/png'),
                width=256,
                height=256,
            )
            pictured = self.make_event(
                title='Con foto',
                slug='con-foto',
                start=today + timedelta(days=3),
                featured_image=image,
            )
            home = self.client.get(path='/')
            detail = self.client.get(path=pictured.url)
        self.assertContains(response=home, text='event-cover-photo')
        self.assertContains(response=home, text='alt="Afiche del taller"')
        self.assertContains(response=detail, text='event-hero-photo')
        self.assertContains(response=detail, text='alt="Afiche del taller"')
        self.assertIn('fill-1200x630', detail.content.decode())

    def test_homepage_lists_upcoming_events_for_search_engines(self) -> None:
        """La portada publica la lista de lo que viene, con nombre y URL absoluta."""
        today = self.start_of_today()
        event = self.make_event(title='Evento anunciado', slug='evento-anunciado', start=today + timedelta(days=1))
        response = self.client.get(path='/')
        listing = self.json_ld(response=response, kind='ItemList')
        self.assertEqual(listing['itemListElement'][0]['name'], 'Evento anunciado')
        self.assertEqual(listing['itemListElement'][0]['url'], event.get_full_url())

    def test_event_photos_do_not_add_a_query_per_card(self) -> None:
        """Las fotos de la portada se leen juntas, y el total sigue bajo 16."""
        today = self.start_of_today()
        image_bytes = (settings.PROJECT_DIR / 'static/pyve_web/brand/icon-navy.png').read_bytes()
        with TemporaryDirectory(dir=settings.BASE_DIR) as media_root, override_settings(MEDIA_ROOT=media_root):
            def pictured(name: str, slug: str, start: datetime) -> EventPageModel:
                """Publica un evento con foto y deja los recortes ya generados."""
                image = get_image_model().objects.create(
                    title=name,
                    file=SimpleUploadedFile(name=f'{slug}.png', content=image_bytes, content_type='image/png'),
                    width=256,
                    height=256,
                )
                image.get_rendition('fill-640x360')
                image.get_rendition('fill-960x540')
                return self.make_event(title=name, slug=slug, start=start, featured_image=image)

            pictured(name='Foto 0', slug='foto-0', start=today + timedelta(days=1))
            self.client.get(path='/')
            PrivacyLedger.forget()
            with CaptureQueriesContext(connection) as one:
                self.client.get(path='/')
            pictured(name='Foto 1', slug='foto-1', start=today + timedelta(days=2))
            pictured(name='Foto 2', slug='foto-2', start=today + timedelta(days=3))
            PrivacyLedger.forget()
            with CaptureQueriesContext(connection) as three:
                response = self.client.get(path='/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response=response, text='Foto 0')
        self.assertContains(response=response, text='Foto 2')
        rendition_reads = [query for query in three if 'wagtailimages_rendition' in query['sql']]
        self.assertLessEqual(len(rendition_reads), 2)
        self.assertLess(len(three), 16)
        self.assertEqual(len(one), len(three))


class BlogDesignTests(PublicSiteMixIn, TestCase):
    """El orden del índice y el cuerpo del post usan las plantillas nuevas."""

    def setUp(self) -> None:
        """Publica un blog con dos posts debajo de la portada."""
        self.home = self.make_home()
        self.blog = self.home.add_child(instance=PyVEBlogPageModel(title='Blog', slug='blog'))

    def test_blog_index_lists_newest_posts_first(self) -> None:
        """Quien lee ve el post más nuevo antes que uno más viejo."""
        self.blog.add_child(
            instance=PyVEBlogPostPageModel(
                title='Viejo',
                slug='viejo',
                publish_date=date(2026, 1, 1),
            )
        )
        self.blog.add_child(
            instance=PyVEBlogPostPageModel(
                title='Nuevo',
                slug='nuevo',
                publish_date=date(2026, 3, 1),
            )
        )
        response = self.client.get(path='/blog/')
        html = response.content.decode()
        self.assertLess(html.index('Nuevo'), html.index('Viejo'))
        self.assertContains(response=response, text='Noticias, tutoriales y artículos')

    def test_home_lists_published_notes_and_skips_the_strip_when_there_are_none(self) -> None:
        """Del blog sale solo cuando hay una nota publicada y destacada."""
        empty = self.client.get(path='/')
        self.assertNotContains(response=empty, text='Algunas notas recientes')
        self.post = self.blog.add_child(
            instance=PyVEBlogPostPageModel(
                title='Una nota reciente',
                slug='una-nota-reciente',
                publish_date=date(2026, 9, 11),
                featured=True,
            )
        )
        response = self.client.get(path='/')
        self.assertContains(response=response, text='Del blog')
        self.assertContains(response=response, text='Algunas notas recientes, para quien quiera leer con más calma.')
        self.assertContains(response=response, text='Ir al blog')
        self.assertContains(response=response, text='Una nota reciente')
        self.assertNotContains(response=response, text='Lo que la comunidad ha publicado')
        self.assertNotContains(response=response, text='El blog está en pie')

    def test_post_body_renders_heading_quote_and_list(self) -> None:
        """La plantilla del artículo le pone estilo al stream que ya existe, no al marcado de fábrica."""
        post = self.blog.add_child(
            instance=PyVEBlogPostPageModel(
                title='Una nota',
                slug='una-nota',
                publish_date=date(2026, 2, 2),
                body=[
                    (
                        'content',
                        [
                            ('heading', 'Un título de sección'),
                            ('paragraph', '<p>Un párrafo del artículo.</p>'),
                            ('pullquote', {'quote': 'Una frase para recordar', 'attribution': 'PyVE'}),
                            ('list', ['Primero', 'Segundo']),
                        ],
                    ),
                ],
            )
        )
        response = self.client.get(path=post.url)
        self.assertContains(response=response, text='Un título de sección')
        self.assertContains(response=response, text='Un párrafo del artículo.')
        self.assertContains(response=response, text='Una frase para recordar')
        self.assertContains(response=response, text='Primero')
        self.assertContains(response=response, text='value="blog-post"')
        self.assertContains(response=response, text='Volver al blog')
