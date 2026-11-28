"""Rendering tests for the public design system and the home page blocks."""

from datetime import date

from django.conf import settings
from django.db import connection
from django.template.loader import render_to_string
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from wagtail.models import Page, Site

from pyve_web.pyve_site.models import PyVEBlogPageModel, PyVEBlogPostPageModel, PyVEHomePageModel


class PublicSiteMixIn:
    """Creates the Spanish home page and points the default site at it."""

    def make_home(self) -> PyVEHomePageModel:
        """Publishes a home page at the root of the default site."""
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
    """Checks the reusable cards and buttons without going through a page."""

    def test_person_card_shows_the_name_and_role(self) -> None:
        """A person card is ready for the organizers page."""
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
        """An event card carries the date, the place, and a link."""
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
        """The same button partial covers navigation and the signup form."""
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
    """The home page stays useful before an editor fills the stream, and renders blocks after."""

    def setUp(self) -> None:
        """Starts each test from the default home page."""
        self.home = self.make_home()

    def test_home_page_does_not_query_once_per_navigation_slot(self) -> None:
        """The header and footer share one child lookup instead of a query per hub link."""
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(path='/')
        self.assertEqual(response.status_code, 200)
        restriction_queries = [
            query for query in captured if 'wagtailcore_pageviewrestriction' in query['sql']
        ]
        self.assertLessEqual(len(restriction_queries), 4)
        self.assertLess(len(captured), 30)

    def test_base_template_renders_the_theme_toggle_and_head_script(self) -> None:
        """The header can switch themes, and the head script applies the choice before paint."""
        response = self.client.get(path='/')
        self.assertContains(response=response, text='data-theme-toggle')
        self.assertContains(response=response, text="localStorage.getItem('pyve-theme')")
        self.assertContains(response=response, text='aria-pressed="false"')
        self.assertContains(response=response, text='Activar tema oscuro')
        english = self.client.get(path='/en/')
        self.assertContains(response=english, text='Turn on dark theme')

    def test_empty_home_says_the_community_is_alive(self) -> None:
        """Without stream content, the page still invites people in."""
        response = self.client.get(path='/')
        self.assertContains(response=response, text='Python Venezuela sigue adelante')
        self.assertContains(response=response, text='La comunidad pythonista venezolana está viva')
        self.assertContains(response=response, text='name="email"')
        self.assertContains(response=response, text='field-control')
        self.assertContains(response=response, text='value="home-page"')
        self.assertContains(response=response, text='Código de conducta')
        self.assertNotContains(response=response, text='guacamaya_video.mp4')
        self.assertNotContains(response=response, text='<video')
        self.assertNotContains(response=response, text='bootstrap')
        self.assertNotContains(response=response, text='cdn.jsdelivr.net')
        self.assertContains(response=response, text='fonts.googleapis.com')
        self.assertContains(response=response, text='fonts.gstatic.com')
        self.assertContains(response=response, text='/static/pyve_web/bundle/assets/pyve.css')
        self.assertContains(response=response, text='/static/pyve_web/bundle/assets/pyve.js')
        self.assertNotContains(response=response, text='/static/pyve_web/css/pyve_web.css')

    def test_streamfield_blocks_replace_the_fallback_copy(self) -> None:
        """Editor-built sections render, and the waiting-page copy stays out."""
        self.home.body = [
            (
                'hero',
                {
                    'eyebrow': 'En marcha',
                    'title': 'Un título del bloque',
                    'text': 'Texto del bloque hero.',
                    'anchor': 'arriba',
                    'links': [{'label': 'Ir al blog', 'url': '/blog/'}],
                },
            ),
            (
                'feature_grid',
                {
                    'eyebrow': 'Frentes',
                    'title': 'Lo que el bloque lista',
                    'intro': 'Introducción del bloque.',
                    'anchor': 'frentes',
                    'features': [
                        {'title': 'Charlas', 'text': 'Nos vemos.', 'href': '/blog/', 'href_label': 'Ver notas'},
                    ],
                },
            ),
            (
                'stats_callout',
                {
                    'eyebrow': '',
                    'title': 'Cifras del bloque',
                    'text': 'Una nota del bloque.',
                    'anchor': '',
                    'stats': [{'value': '2', 'label': 'Idiomas', 'detail': 'ES y EN'}],
                },
            ),
            (
                'rich_text',
                {
                    'eyebrow': '',
                    'title': 'Nota del bloque',
                    'body': '<p>Párrafo del bloque de texto.</p>',
                    'anchor': 'nota',
                },
            ),
            (
                'call_to_action',
                {
                    'eyebrow': '',
                    'title': 'Súmate desde el bloque',
                    'text': 'El bloque invita.',
                    'button_label': 'Ver la lista',
                    'button_url': '#participar',
                    'anchor': '',
                },
            ),
        ]
        self.home.save()

        response = self.client.get(path='/')
        self.assertContains(response=response, text='Un título del bloque')
        self.assertContains(response=response, text='Lo que el bloque lista')
        self.assertContains(response=response, text='Charlas')
        self.assertContains(response=response, text='Cifras del bloque')
        self.assertContains(response=response, text='Párrafo del bloque de texto.')
        self.assertContains(response=response, text='Súmate desde el bloque')
        self.assertContains(response=response, text='href="#participar"')
        self.assertContains(response=response, text='id="participar"')
        self.assertNotContains(response=response, text='Python Venezuela sigue adelante')
        self.assertNotContains(response=response, text='autoplay')

    def test_hub_slot_uses_a_published_child_page(self) -> None:
        """A live page with the slot slug replaces the homepage anchor."""
        self.home.add_child(instance=PyVEBlogPageModel(title='Acerca', slug='acerca'))
        response = self.client.get(path='/')
        self.assertContains(response=response, text='href="/acerca/"')

    def test_compiled_stylesheet_includes_the_design_system(self) -> None:
        """The compiled stylesheet still defines the shared components."""
        css_path = settings.BASE_DIR / 'pyve_web' / 'static' / 'pyve_web' / 'bundle' / 'assets' / 'pyve.css'
        css = css_path.read_text(encoding='utf-8')
        self.assertIn('.btn-primary', css)
        self.assertIn('--paper', css)


class BlogDesignTests(PublicSiteMixIn, TestCase):
    """Blog index order and the post body use the new templates."""

    def setUp(self) -> None:
        """Publishes a blog with two posts under the home page."""
        self.home = self.make_home()
        self.blog = self.home.add_child(instance=PyVEBlogPageModel(title='Blog', slug='blog'))

    def test_blog_index_lists_newest_posts_first(self) -> None:
        """Readers see the latest post before an older one."""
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

    def test_post_body_renders_heading_quote_and_list(self) -> None:
        """The article template styles the existing stream instead of the stock markup."""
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
