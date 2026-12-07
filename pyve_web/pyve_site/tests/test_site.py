"""Pruebas de las páginas públicas, el SEO y el cambio de idioma."""

import json
import re
from datetime import date
from importlib import import_module
from importlib.metadata import PackageNotFoundError, version
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import translation
from wagtail.images import get_image_model
from wagtail.models import Locale, Page, PageViewRestriction, Site

from pyve_web.pyve_site.core.privacy import PrivacyLedger
from pyve_web.pyve_site.models import JoinListPageModel, PyVEBlogPageModel, PyVEBlogPostPageModel, PyVEHomePageModel
from pyve_web.pyve_site.models.blog import (
    JOIN_LIST_HEADLINE,
    JOIN_LIST_INTRO,
    JOIN_LIST_SEARCH_DESCRIPTION,
    JOIN_LIST_SEO_TITLE,
)

join_list_migration = import_module(name='pyve_web.pyve_site.migrations.0013_join_list_page')


class SEOTests(TestCase):
    """La portada por defecto deja ver las etiquetas que lee un buscador."""

    def setUp(self) -> None:
        """Publica una portada y la deja como sitio por defecto."""
        self.root_page = Page.objects.get(id=1)
        self.home_page = PyVEHomePageModel(
            title='Home',
            slug='home-page',
        )
        self.root_page.add_child(instance=self.home_page)
        Site.objects.all().delete()
        Site.objects.create(hostname='localhost', root_page=self.home_page, is_default_site=True, port=80)

    def test_homepage_seo_meta_tags(self) -> None:
        """La portada tiene título, descripción y etiquetas para redes."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        description = (
            'En 2026 estamos uniendo esfuerzos para reunir a quienes programan en Python '
            'en Venezuela y en el exterior. Únete en WhatsApp, en Telegram o en la lista.'
        )
        self.assertContains(response, '<title>Python Venezuela | Uniendo esfuerzos en 2026</title>', html=True)
        self.assertContains(response, '<meta name="author" content="Miguel Sanda">', html=True)
        self.assertContains(response, f'<meta name="description" content="{description}">', html=True)
        self.assertContains(response, 'property="og:title"')
        self.assertContains(response, f'<meta property="og:description" content="{description}">', html=True)
        self.assertContains(response, f'<meta name="twitter:description" content="{description}">', html=True)
        self.assertContains(response, 'property="og:image"')
        self.assertContains(response, '© 2026 Python Venezuela')
        self.assertContains(response, 'Mantenido por')
        self.assertContains(response, '<a href="mailto:miguel@python.org.ve">Miguel Sanda</a>', html=True)
        scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', response.content.decode(), re.S)
        website = json.loads(scripts[0])
        publisher = website['publisher']
        self.assertEqual(website['@type'], 'WebSite')
        self.assertEqual(website['description'], description)
        self.assertEqual(website['author']['@type'], 'Person')
        self.assertEqual(website['author']['name'], 'Miguel Sanda')
        self.assertEqual(website['author']['email'], 'mailto:miguel@python.org.ve')
        self.assertEqual(publisher['@type'], 'Organization')
        self.assertEqual(publisher['name'], 'Python Venezuela')
        self.assertEqual(publisher['foundingDate'], '2026')
        self.assertEqual(publisher['description'], description)
        self.assertEqual(publisher['url'], website['url'])
        self.assertIn('pyve_web/brand/og.png', publisher['logo'])
        self.assertEqual(
            publisher['sameAs'],
            ['https://x.com/PyVEOficial', 'https://github.com/Python-Venezuela'],
        )

    def test_robots_txt(self) -> None:
        """robots.txt nombra un user agent y apunta al sitemap."""
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertIn('User-agent: *', response.content.decode())
        self.assertIn('Sitemap:', response.content.decode())

    def test_sitemap_xml(self) -> None:
        """El sitemap usa el namespace XML de siempre."""
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        self.assertIn('http://www.sitemaps.org/schemas/sitemap/0.9', response.content.decode())


class PageSEOTests(TestCase):
    """El título y la descripción que escribe el editor le ganan a los generados."""

    def setUp(self) -> None:
        """Publica una portada, un blog y un artículo en example.com."""
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(
            title='Home', slug='home-page', seo_title='Custom home title', search_description='Home description',
        ))
        Site.objects.all().delete()
        Site.objects.create(hostname='www.example.com', root_page=self.home, is_default_site=True, port=443)
        self.blog = self.home.add_child(instance=PyVEBlogPageModel(title='Blog', slug='blog'))
        self.post = self.blog.add_child(instance=PyVEBlogPostPageModel(
            title='Article', slug='article', seo_title='Search title', search_description='Article description',
            excerpt='<p>Excerpt with <b>formatting</b></p>', publish_date=date(2026, 1, 1),
        ))

    def test_editor_fields_and_canonical_social_metadata(self) -> None:
        """Un query de campaña no reemplaza la URL canónica del artículo."""
        response = self.client.get('/blog/article/?utm_source=test')
        self.assertContains(response, '<title>Search title</title>', html=True)
        self.assertContains(response, '<meta name="description" content="Article description">', html=True)
        self.assertContains(response, '<link rel="canonical" href="https://www.example.com/blog/article/">', html=True)
        self.assertContains(response, '<meta property="og:url" content="https://www.example.com/blog/article/">', html=True)
        self.assertContains(response, '<meta property="og:title" content="Search title">', html=True)
        self.assertContains(response, '<meta property="og:type" content="article">', html=True)
        self.assertNotContains(response, 'name="keywords"')

    def test_home_editor_fields_are_not_overridden(self) -> None:
        """El título editorial se respeta. La descripción de la portada es la frase fija."""
        response = self.client.get('/')
        self.assertContains(response, '<title>Custom home title</title>', html=True)
        self.assertContains(
            response,
            '<meta name="description" content="En 2026 estamos uniendo esfuerzos para reunir a quienes programan '
            'en Python en Venezuela y en el exterior. Únete en WhatsApp, en Telegram o en la lista.">',
            html=True,
        )
        self.assertNotContains(response, 'content="Home description"')

    def test_shared_footer_shows_installed_version(self) -> None:
        """El pie muestra la versión instalada y quien mantiene el sitio."""
        installed_version = version('python-venezuela')
        for path in ('/', '/blog/article/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, f'Python Venezuela · v{installed_version}')
                self.assertContains(response, '© 2026 Python Venezuela')
                self.assertContains(response, '<a href="mailto:miguel@python.org.ve">Miguel Sanda</a>', html=True)

    def test_footer_is_hidden_when_package_metadata_is_unavailable(self) -> None:
        """El pie se queda callado si no se puede leer la metadata del paquete."""
        with patch('pyve_web.pyve_site.templatetags.site_tags.version', side_effect=PackageNotFoundError):
            response = self.client.get('/')
        self.assertNotContains(response, 'Python Venezuela · v')

    def test_excerpt_fallback_and_safe_article_json(self) -> None:
        """Si falta la descripción de búsqueda, se usa el extracto, y el JSON no se sale de su script."""
        self.post.search_description = ''
        self.post.title = 'Article </script> & more'
        self.post.save()
        response = self.client.get('/blog/article/')
        self.assertContains(response, '<meta name="description" content="Excerpt with formatting">', html=True)
        scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', response.content.decode(), re.S)
        article = next(json.loads(script) for script in scripts if 'BlogPosting' in script)
        self.assertEqual(article['headline'], 'Article </script> & more')
        self.assertEqual(article['datePublished'], '2026-01-01')
        self.assertEqual(article['mainEntityOfPage'], 'https://www.example.com/blog/article/')
        self.assertNotIn('</script>', next(script for script in scripts if 'BlogPosting' in script))

    def test_featured_image_used_for_social_and_article_data(self) -> None:
        """La imagen destacada es la que se comparte con el artículo."""
        with TemporaryDirectory(dir=settings.BASE_DIR) as media_root, override_settings(MEDIA_ROOT=media_root):
            image_data = (settings.PROJECT_DIR / 'static/pyve_web/brand/icon-navy.png').read_bytes()
            image = get_image_model().objects.create(
                title='Featured', file=SimpleUploadedFile(name='featured.png', content=image_data, content_type='image/png'),
                width=256, height=256,
            )
            self.post.featured_image = image
            self.post.save()
            response = self.client.get('/blog/article/')
            image_url = 'https://www.example.com' + image.get_rendition('fill-1200x630').url
            self.assertContains(response, f'<meta property="og:image" content="{image_url}">', html=True)
            scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', response.content.decode(), re.S)
            article = next(json.loads(script) for script in scripts if 'BlogPosting' in script)
            self.assertEqual(article['image'], image_url)

    def test_only_live_public_translations_are_advertised(self) -> None:
        """Las traducciones ocultas o sin publicar no salen como alternativas."""
        english = Locale.objects.create(language_code='en')
        translated_home = self.home.copy_for_translation(english)
        translated_home.live = True
        translated_home.save()
        translated_blog = self.blog.copy_for_translation(english)
        translated_blog.live = True
        translated_blog.save()
        translated_post = self.post.copy_for_translation(english)
        translated_post.slug = 'translated'
        translated_post.live = True
        translated_post.save()
        response = self.client.get('/blog/article/')
        self.assertContains(response, '<link rel="alternate" hreflang="es" href="https://www.example.com/blog/article/">', html=True)
        self.assertContains(response, '<link rel="alternate" hreflang="en" href="https://www.example.com/en/blog/translated/">', html=True)
        PageViewRestriction.objects.create(page=translated_post, restriction_type='login')
        response = self.client.get('/blog/article/')
        self.assertNotContains(response, 'hreflang="en"')
        PageViewRestriction.objects.filter(page=translated_post).delete()
        translated_post.live = False
        translated_post.save()
        response = self.client.get('/blog/article/')
        self.assertNotContains(response, 'hreflang="en"')

    def test_robots_uses_configured_site(self) -> None:
        """robots.txt apunta al sitemap del sitio configurado."""
        response = self.client.get('/robots.txt')
        self.assertContains(response, 'Sitemap: https://www.example.com/sitemap.xml')


class InternationalizationTests(TestCase):
    """El español es el idioma por defecto, y el inglés vive en /en/."""

    def setUp(self) -> None:
        """Publica una portada en localhost."""
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(title='Home', slug='home-page'))
        Site.objects.all().delete()
        Site.objects.create(hostname='localhost', root_page=self.home, is_default_site=True, port=80)

    def test_language_configuration(self) -> None:
        """Wagtail traduce los mismos idiomas que Django."""
        self.assertTrue(settings.WAGTAIL_I18N_ENABLED)
        self.assertEqual(settings.WAGTAIL_CONTENT_LANGUAGES, settings.LANGUAGES)

    def test_homepage_uses_url_language(self) -> None:
        """El idioma lo decide la URL, no el Accept-Language del navegador."""
        spanish = self.client.get('/', HTTP_ACCEPT_LANGUAGE='en')
        self.assertContains(spanish, '<html lang="es">')
        self.assertContains(spanish, '<title>Python Venezuela | Uniendo esfuerzos en 2026</title>', html=True)
        self.assertContains(spanish, 'en cualquier parte del mundo')
        self.assertContains(spanish, 'Mantenido por')

        english = self.client.get('/en/', HTTP_ACCEPT_LANGUAGE='es')
        self.assertContains(english, '<html lang="en">')
        self.assertContains(english, '<title>Python Venezuela | Joining efforts in 2026</title>', html=True)
        self.assertContains(english, 'anywhere in the world')
        self.assertContains(english, 'Maintained by')
        self.assertContains(english, 'action="/en/subscribers/new/?next=/en/"')
        self.assertContains(english, 'href="/en/"')
        self.assertContains(english, 'href="/en/blog/"')

    def test_language_selector_and_public_routes(self) -> None:
        """El formulario de idioma salta entre / y /en/, e ignora un next de otro sitio."""
        response = self.client.post('/i18n/setlang/', {'language': 'en', 'next': '/'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/en/')
        self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, 'en')

        response = self.client.post('/i18n/setlang/', {'language': 'es', 'next': '/en/'})
        self.assertEqual(response.url, '/')
        with translation.override('en'):
            self.assertEqual(reverse('pyve_subscribers:subscribe-new'), '/en/subscribers/new/')
            self.assertEqual(reverse('set_language'), '/i18n/setlang/')
        self.assertEqual(self.client.get('/robots.txt').status_code, 200)
        self.assertEqual(self.client.get('/sitemap.xml').status_code, 200)
        response = self.client.post('/i18n/setlang/', {'language': 'en', 'next': '//evil.example/'})
        self.assertEqual(response.url, '/en/')

    def test_translated_pages_and_featured_posts(self) -> None:
        """Cada idioma lista sus propios posts destacados y su propia URL del blog."""
        english_locale = Locale.objects.create(language_code='en')
        english_home = self.home.copy_for_translation(english_locale)
        english_home.live = True
        english_home.save()
        blog = self.home.add_child(instance=PyVEBlogPageModel(title='Blog', slug='blog'))
        english_blog = blog.copy_for_translation(english_locale)
        english_blog.slug = 'news'
        english_blog.live = True
        english_blog.save()
        post = blog.add_child(instance=PyVEBlogPostPageModel(
            title='Artículo', slug='articulo', publish_date=date(2026, 1, 1), featured=True,
        ))
        english_post = post.copy_for_translation(english_locale)
        english_post.title = 'Article'
        english_post.slug = 'article'
        english_post.live = True
        english_post.save()

        spanish = self.client.get('/?search=python')
        self.assertContains(spanish, 'Artículo')
        self.assertNotContains(spanish, '>Article</a>')
        english = self.client.get('/en/')
        self.assertContains(english, 'Article')
        self.assertNotContains(english, 'Artículo')
        self.assertContains(english, 'href="/en/news/"')

        spanish_blog = self.client.get('/blog/?search=python')
        self.assertContains(spanish_blog, 'value="/en/news/?search=python"')
        response = self.client.post('/i18n/setlang/', {'language': 'en', 'next': '/en/news/?search=python'})
        self.assertEqual(response.url, '/en/news/?search=python')
        english_blog_response = self.client.get('/en/news/?search=python')
        self.assertContains(english_blog_response, 'value="/blog/?search=python"')
        response = self.client.post('/i18n/setlang/', {'language': 'es', 'next': '/blog/?search=python'})
        self.assertEqual(response.url, '/blog/?search=python')

        english_post.live = False
        english_post.save()
        spanish_post = self.client.get('/blog/articulo/')
        self.assertContains(spanish_post, 'value="/en/"')


class JoinListPageTests(TestCase):
    """La página /unirse/ y los enlaces de la portada que llevan hasta ella."""

    def setUp(self) -> None:
        """Publica una portada y la deja como sitio por defecto."""
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(title='Home', slug='home-page'))
        Site.objects.all().delete()
        Site.objects.create(hostname='localhost', root_page=self.home, is_default_site=True, port=80)

    def publish_join_page(self) -> JoinListPageModel:
        """Corre el alta de la migración y devuelve la página publicada."""
        join_list_migration.JoinListSeed.apply(None, None)
        return JoinListPageModel.objects.get()

    def test_page_shows_the_form_the_headline_and_the_seo_head(self) -> None:
        """/unirse/ responde 200, con el formulario, el titular y las metas de siempre."""
        page = self.publish_join_page()
        response = self.client.get(path='/unirse/')
        canonical = page.get_full_url()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response=response, text=f'<h1 class="page-title">{JOIN_LIST_HEADLINE}</h1>', html=True)
        self.assertContains(response=response, text=JOIN_LIST_INTRO)
        self.assertContains(response=response, text='comunidad principal')
        self.assertContains(response=response, text='comunidad original')
        self.assertContains(response=response, text='name="email"')
        self.assertContains(response=response, text='name="csrfmiddlewaretoken"')
        self.assertContains(response=response, text='action="/subscribers/new/?next=/unirse/"')
        self.assertContains(response=response, text='value="unirse"')
        self.assertContains(response=response, text='method="post"')
        self.assertContains(response=response, text=f'<title>{JOIN_LIST_SEO_TITLE}</title>', html=True)
        self.assertContains(
            response=response,
            text=f'<meta name="description" content="{JOIN_LIST_SEARCH_DESCRIPTION}">',
            html=True,
        )
        self.assertContains(response=response, text=f'<link rel="canonical" href="{canonical}">', html=True)
        self.assertContains(
            response=response,
            text=f'<meta property="og:title" content="{JOIN_LIST_SEO_TITLE}">',
            html=True,
        )
        self.assertContains(
            response=response,
            text=f'<meta property="og:description" content="{JOIN_LIST_SEARCH_DESCRIPTION}">',
            html=True,
        )
        self.assertContains(response=response, text=f'<meta property="og:url" content="{canonical}">', html=True)
        self.assertContains(
            response=response,
            text=f'<meta name="twitter:title" content="{JOIN_LIST_SEO_TITLE}">',
            html=True,
        )
        self.assertContains(
            response=response,
            text=f'<meta name="twitter:description" content="{JOIN_LIST_SEARCH_DESCRIPTION}">',
            html=True,
        )
        self.assertContains(
            response=response,
            text='<meta name="twitter:card" content="summary_large_image">',
            html=True,
        )
        lowered = response.content.decode().lower()
        for retired in ('fundador', 'histórico', 'historico', 'archivado', 'archived'):
            self.assertNotIn(retired, lowered)

    def test_empty_fields_keep_the_defaults_and_editor_text_wins(self) -> None:
        """Sin texto editorial salen los de siempre. Lo que escribe el editor reemplaza eso."""
        page = self.publish_join_page()
        page.headline = ''
        page.intro = ''
        page.seo_title = ''
        page.search_description = ''
        page.save()
        cleared = self.client.get(path='/unirse/')
        self.assertContains(response=cleared, text=JOIN_LIST_HEADLINE)
        self.assertContains(response=cleared, text=JOIN_LIST_INTRO)
        self.assertContains(response=cleared, text=f'<title>{JOIN_LIST_SEO_TITLE}</title>', html=True)
        self.assertContains(
            response=cleared,
            text=f'<meta name="description" content="{JOIN_LIST_SEARCH_DESCRIPTION}">',
            html=True,
        )

        page.headline = 'Pasa por aquí'
        page.intro = 'Deja tu correo y te escribimos cuando haya un aviso.'
        page.seo_title = 'Lista de avisos'
        page.search_description = 'Avisos de Python Venezuela por correo.'
        page.save()
        edited = self.client.get(path='/unirse/')
        self.assertContains(response=edited, text='<h1 class="page-title">Pasa por aquí</h1>', html=True)
        self.assertContains(response=edited, text='Deja tu correo y te escribimos cuando haya un aviso.')
        self.assertContains(response=edited, text='<title>Lista de avisos</title>', html=True)
        self.assertContains(
            response=edited,
            text='<meta name="description" content="Avisos de Python Venezuela por correo.">',
            html=True,
        )

    def test_home_links_to_the_page_and_old_hash_is_sent_there(self) -> None:
        """La portada enlaza la página, y el ancla vieja #lista redirige en el navegador."""
        page = self.publish_join_page()
        response = self.client.get(path='/')
        html = response.content.decode()
        happening = html.split('id="que-esta-pasando"', maxsplit=1)[1].split('<section', maxsplit=1)[0]
        self.assertIn(f'href="{page.url}"', happening)
        self.assertIn(f'href="{page.url}"', html.split('<footer', maxsplit=1)[1])
        self.assertNotIn('href="#lista"', html)
        self.assertIn("location.hash === '#lista'", html)
        self.assertIn(f"location.replace('{page.url}')", html)
        self.assertContains(response=response, text='name="email"')
        self.assertContains(response=response, text='value="home-page"')

        english = self.client.get(path='/en/')
        self.assertContains(response=english, text=f'href="{page.url}"')
        self.assertContains(response=english, text='Sign up for the list')
        self.assertNotContains(response=english, text='href="/en/unirse/"')

        page.slug = 'avisos'
        page.save()
        renamed = self.client.get(path='/')
        self.assertContains(response=renamed, text='href="/avisos/"')
        self.assertContains(response=renamed, text="location.replace('/avisos/')")
        self.assertNotContains(response=renamed, text='href="/unirse/"')

    def test_migration_creates_the_page_once(self) -> None:
        """Correr el alta dos veces deja una sola página, publicada bajo la portada."""
        self.assertEqual(JoinListPageModel.objects.count(), 0)
        join_list_migration.JoinListSeed.apply(None, None)
        page = JoinListPageModel.objects.get()
        page.title = 'Avisos editados'
        page.save()
        join_list_migration.JoinListSeed.apply(None, None)
        self.assertEqual(JoinListPageModel.objects.count(), 1)
        page.refresh_from_db()
        self.assertEqual(page.title, 'Avisos editados')
        self.assertEqual(page.slug, 'unirse')
        self.assertTrue(page.live)
        self.assertEqual(page.get_parent().pk, self.home.pk)
        self.assertEqual(self.client.get(path='/unirse/').status_code, 200)

    def test_home_stays_under_sixteen_queries_with_the_join_page(self) -> None:
        """Con la página publicada, la portada sigue costando menos de 16 consultas."""
        self.publish_join_page()
        PrivacyLedger.forget()
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(path='/')
        self.assertEqual(response.status_code, 200)
        self.assertLess(len(captured), 16)
        self.assertContains(response=response, text='href="/unirse/"')
