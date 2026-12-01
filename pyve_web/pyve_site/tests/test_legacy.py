"""Pruebas de la página Legado: secciones, videos, créditos y el menú."""

import re
from html.parser import HTMLParser
from io import StringIO

from django.core.management import call_command
from django.template import Context, Template
from django.test import SimpleTestCase, TestCase
from wagtail.models import Locale, Page, Site

from pyve_web.pyve_site.legacy_content import LegacyCatalog
from pyve_web.pyve_site.models import LegacyPageModel, PyVEHomePageModel


class LooseAddressCheck(HTMLParser):
    """Junta direcciones que se leen fuera de un enlace."""

    ADDRESS = re.compile(r'https?://|www\.|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', re.IGNORECASE)

    def __init__(self) -> None:
        """Arranca el recorrido sin anclas abiertas."""
        super().__init__()
        self.anchor_depth = 0
        self.hidden_depth = 0
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Cuenta anclas y se salta el texto de script y de style."""
        if tag in {'script', 'style'}:
            self.hidden_depth += 1
        if tag == 'a':
            self.anchor_depth += 1

    def handle_endtag(self, tag: str) -> None:
        """Cierra lo que abrió handle_starttag."""
        if tag in {'script', 'style'} and self.hidden_depth:
            self.hidden_depth -= 1
        if tag == 'a' and self.anchor_depth:
            self.anchor_depth -= 1

    def handle_data(self, data: str) -> None:
        """Guarda una dirección solo si está suelta en el texto."""
        if self.hidden_depth or self.anchor_depth:
            return
        self.found.extend(self.ADDRESS.findall(data))


class LegacyCopyLinkTests(SimpleTestCase):
    """Los sitios que el archivo nombra en una frase pasan a ser enlaces."""

    def test_known_hosts_and_mail_become_links(self) -> None:
        """www, el dominio pelado y los dos correos quedan con href, y python.info.ve no."""
        text = (
            'Hoy es www.python.org.ve. El CNAME apunta a python.org.ve. '
            'pyve.github.io redirige. Escribe a python-venezuela@googlegroups.com '
            'o a conferences@python.org. python.info.ve se queda afuera.'
        )
        html = LegacyCatalog.link_known_sites(text=text)
        self.assertEqual(html.count('href="https://www.python.org.ve/"'), 2)
        self.assertIn('>www.python.org.ve</a>', html)
        self.assertIn('>python.org.ve</a>', html)
        self.assertNotIn('>www.<a', html)
        self.assertIn('href="https://pyve.github.io/"', html)
        self.assertIn('href="mailto:python-venezuela@googlegroups.com"', html)
        self.assertIn('href="mailto:conferences@python.org"', html)
        self.assertNotIn('href="http://python.info.ve', html)
        self.assertNotIn('href="https://python.info.ve', html)
        self.assertIn('python.info.ve', html)

    def test_an_existing_anchor_is_left_alone(self) -> None:
        """Si el sitio ya está dentro de un enlace, no se arma otro adentro."""
        already = '<a href="https://www.python.org.ve/">www.python.org.ve</a>'
        self.assertEqual(LegacyCatalog.link_known_sites(text=already), already)

    def test_template_filter_escapes_markup_and_then_links(self) -> None:
        """Un menor que en el texto no se vuelve HTML, y el sitio sí se enlaza."""
        rendered = Template('{% load legacy_tags %}{{ text|enlazar_sitios }}').render(
            context=Context({'text': 'Ver <b> www.python.org.ve'}),
        )
        self.assertIn('href="https://www.python.org.ve/"', rendered)
        self.assertIn('&lt;b&gt;', rendered)
        self.assertNotIn('<b>', rendered)


class LegacyPageTests(TestCase):
    """La página se puede publicar bajo la portada y pinta el archivo verificado."""

    def setUp(self) -> None:
        """Publica una portada en español y la deja como raíz del sitio."""
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(title='Inicio', slug='inicio'))
        Site.objects.all().delete()
        Site.objects.create(
            hostname='localhost',
            port=80,
            root_page=self.home,
            is_default_site=True,
        )

    def publish_legacy(self, *, intro: str = '') -> LegacyPageModel:
        """Crea la página Legado en español y la publica."""
        page = LegacyPageModel(title='Legado', slug='legado', intro=intro)
        self.home.add_child(instance=page)
        page.save_revision().publish()
        return page

    def test_menu_omits_legado_until_the_page_is_published(self) -> None:
        """Sin la página publicada, Comunidad no inventa un enlace a Legado.

        La convocatoria de la portada sí nombra /legado/. El menú no.
        """
        response = self.client.get(path='/')
        html = response.content.decode()
        navigation = html.split('id="site-nav-panel"', 1)[1].split('</nav>', 1)[0]
        community = html.split('<h2>Comunidad</h2>', 1)[1].split('<h2>', 1)[0]
        self.assertNotIn('href="/legado/"', navigation)
        self.assertNotIn('>Legado<', navigation)
        self.assertNotIn('href="/legado/"', community)
        self.assertIn('href="/legado/"', html)

    def test_published_page_is_linked_from_the_nav_and_the_footer(self) -> None:
        """Con la página en vivo, el menú y el pie usan su título y su URL."""
        self.publish_legacy()
        response = self.client.get(path='/')
        html = response.content.decode()
        self.assertGreaterEqual(html.count('href="/legado/"'), 2)
        self.assertGreaterEqual(html.count('>Legado<'), 2)
        on_page = self.client.get(path='/legado/')
        self.assertContains(on_page, 'href="/legado/" aria-current="page"')

    def test_english_menu_points_at_the_english_page(self) -> None:
        """En inglés, Comunidad enlaza /en/legado/ con el título de esa traducción."""
        self.publish_legacy()
        english = Locale.objects.create(language_code='en')
        english_home = self.home.copy_for_translation(locale=english)
        english_home.save_revision().publish()
        page = LegacyPageModel.objects.child_of(other=self.home).get()
        translated = page.copy_for_translation(locale=english)
        translated.title = 'Legacy'
        translated.save_revision().publish()
        home = self.client.get(path='/en/')
        self.assertContains(home, 'href="/en/legado/"')
        self.assertContains(home, '>Legacy<')
        on_page = self.client.get(path='/en/legado/')
        self.assertContains(on_page, 'href="/en/legado/" aria-current="page"')
        self.assertContains(on_page, 'href="/en/"')

    def test_page_renders_the_five_sections_in_order(self) -> None:
        """La plantilla hereda el esqueleto y muestra las secciones en el orden pedido."""
        self.publish_legacy()
        response = self.client.get(path='/legado/')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('site-header', html)
        self.assertIn('id="contenido"', html)
        self.assertIn('legacy-frame', html)
        markers = [
            'Introducción',
            'Entrevistas',
            'Eventos pasados',
            'Recursos y repositorios',
            'Personas',
        ]
        positions = [html.index(marker) for marker in markers]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('la gente que construyó PyVE', html)

    def test_interviews_use_the_nocookie_player_and_credit_jesus_only_on_carlos(self) -> None:
        """Los tres videos están embebidos, y Jesús Gómez entrevista solo en el de Carlos."""
        self.publish_legacy()
        html = self.client.get(path='/legado/').content.decode()
        for video_id in ('mWUzcw7Bzvg', '1R2c86j8Z0o', 'eVb2HipUoI8'):
            self.assertIn(f'https://www.youtube-nocookie.com/embed/{video_id}', html)
            self.assertIn(f'id="entrevista-{video_id}"', html)
        self.assertIn('https://www.youtube.com/channel/UCRwNHOZLuGxUcEXM8-0iUAA', html)
        self.assertEqual(html.count('Lo entrevistó Jesús Gómez'), 1)
        carlos = html.split('id="entrevista-eVb2HipUoI8"', maxsplit=1)[1].split('<article', maxsplit=1)[0]
        luis = html.split('id="entrevista-mWUzcw7Bzvg"', maxsplit=1)[1].split('<article', maxsplit=1)[0]
        nhomar = html.split('id="entrevista-1R2c86j8Z0o"', maxsplit=1)[1].split('<article', maxsplit=1)[0]
        self.assertIn('Lo entrevistó Jesús Gómez', carlos)
        self.assertIn('jackboot7', luis)
        self.assertIn('nhomar', nhomar)
        self.assertNotIn('entrevistó', luis)
        self.assertNotIn('entrevistó', nhomar)

    def test_events_resources_and_people_cite_the_verified_record(self) -> None:
        """Fechas, repos y personas salen del archivo, y no se inventa un login."""
        self.publish_legacy()
        html = self.client.get(path='/legado/').content.decode()
        self.assertIn('Universidad Católica Andrés Bello (UCAB)', html)
        self.assertIn('Hotel Escuela de Los Andes', html)
        self.assertIn('Facultad de Ciencias', html)
        self.assertIn('Torre Empresarial Gran Mundo', html)
        self.assertIn('Biblioteca del CIDA', html)
        self.assertIn('861 conversaciones', html)
        self.assertNotIn('861 mensajes', html)
        self.assertIn('https://github.com/pyve/materiales-eventos', html)
        self.assertIn('https://github.com/pyve/awesome-pyve', html)
        self.assertIn('https://github.com/pyve/documentos', html)
        self.assertIn('https://github.com/pyve/pyve-assets', html)
        self.assertIn('https://github.com/pyve/pyve.github.io', html)
        self.assertIn('https://github.com/Python-Venezuela', html)
        self.assertIn('https://groups.google.com/g/python-venezuela', html)
        self.assertIn('https://t.me/python_venezuela', html)
        self.assertIn('https://x.com/PythonVE', html)
        self.assertIn('https://x.com/PyConVE', html)
        self.assertIn('https://www.facebook.com/python.ve', html)
        self.assertIn('sin iniciar sesión', html)
        for login in (
            'carlosgruiz-dev',
            'nhomar',
            'iferminm',
            'jgomo3',
            'jackboot7',
            'macagua',
            'map0logo',
            'hernanramirez',
            'sebasmagri',
            'satanas',
            'mamcode',
            'davidhdz',
        ):
            self.assertIn(f'https://github.com/{login}', html)
        for name in (
            'Mariano Ramirez',
            'Rafael D. Torres R.',
            'Fernando Crema',
            'Flavio Percoco Premoli',
            'Ernesto Crespo',
            'Miguel Angel Rivera Notararigo',
            'Leonardo Alviarez',
            'Carlos Gutiérrez',
            'Nelson Carrasquel',
        ):
            self.assertIn(name, html)
        self.assertNotIn('https://github.com/lalviarez', html)
        self.assertNotIn('linkedin.com', html)
        self.assertNotIn('ve.pycon.org', html)
        self.assertNotIn('href="http://python.info.ve', html)
        self.assertNotIn('href="https://python.info.ve', html)
        self.assertNotIn('pyconve.com', html)

    def test_copy_does_not_call_miguel_founder(self) -> None:
        """Miguel Sanda no aparece como fundador de la comunidad, ni en español ni en inglés."""
        self.publish_legacy()
        spanish = self.client.get(path='/legado/').content.decode().lower()
        self.assertNotIn('fundador', spanish)
        self.assertNotIn('founder', spanish)
        english_locale = Locale.objects.create(language_code='en')
        english_home = self.home.copy_for_translation(locale=english_locale)
        english_home.save_revision().publish()
        page = LegacyPageModel.objects.child_of(other=self.home).get()
        translated = page.copy_for_translation(locale=english_locale)
        translated.title = 'Legacy'
        translated.intro = ''
        translated.save_revision().publish()
        english = self.client.get(path='/en/legado/').content.decode()
        lowered = english.lower()
        self.assertNotIn('fundador', lowered)
        self.assertNotIn('founder', lowered)
        self.assertIn('Interviews', english)
        self.assertIn('Past events', english)
        self.assertIn('Resources and repositories', english)
        self.assertIn('People', english)
        self.assertIn('people who built PyVE', english)
        self.assertIn('861 conversations', english)

    def test_addresses_are_links_or_buttons_and_the_page_moves_a_little(self) -> None:
        """No queda una dirección suelta, y las acciones se leen como botón o como enlace."""
        self.publish_legacy()
        html = self.client.get(path='/legado/').content.decode()
        loose = LooseAddressCheck()
        loose.feed(html)
        self.assertEqual(loose.found, [])
        main = html.split('<main id="contenido">', maxsplit=1)[1].split('</main>', maxsplit=1)[0]
        for tag in re.findall(r'<a\b[^>]*>', main):
            self.assertIn('class="', tag)
        self.assertIn('class="btn btn-primary"', html)
        self.assertIn('class="btn btn-secondary"', html)
        self.assertIn('btn-quiet', html)
        self.assertIn('class="text-link"', html)
        self.assertIn('>www.python.org.ve</a>', html)
        self.assertIn('Abrir materiales-eventos', html)
        self.assertIn('Ver en YouTube', html)
        self.assertIn('legacy-timeline', html)
        self.assertIn('legacy-jump', html)
        self.assertIn('data-aos="fade-up"', html)
        self.assertIn('animate__fadeIn', html)
        self.assertEqual(html.count('legacy-frame'), 3)
        self.assertNotIn('cdn.jsdelivr.net', html)
        self.assertNotIn('unpkg.com', html)


class LegacySetupTests(TestCase):
    """El comando del hub también publica Legado, en los dos idiomas."""

    def setUp(self) -> None:
        """Publica la portada en español que el comando necesita."""
        root = Page.objects.get(id=1)
        home = root.add_child(instance=PyVEHomePageModel(title='Inicio', slug='inicio'))
        Site.objects.all().delete()
        Site.objects.create(
            hostname='localhost',
            port=80,
            root_page=home,
            is_default_site=True,
        )

    def test_setup_command_creates_the_legacy_page_in_both_languages(self) -> None:
        """Correr el alta deja /legado/ y /en/legado/, y la segunda vez no duplica."""
        call_command('setup_hub_pages', stdout=StringIO())
        spanish = self.client.get(path='/legado/')
        self.assertContains(spanish, '2 de febrero de 2015')
        self.assertContains(spanish, 'youtube-nocookie.com/embed/mWUzcw7Bzvg')
        english = self.client.get(path='/en/legado/')
        self.assertContains(english, '2 February 2015')
        self.assertContains(english, 'Legacy')
        page_count = Page.objects.count()
        call_command('setup_hub_pages', stdout=StringIO())
        self.assertEqual(Page.objects.count(), page_count)
