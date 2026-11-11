from datetime import date

from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from django.utils import translation
from wagtail.models import Locale, Page, Site

from pyve_web.pyve_site.models import PyVEBlogPageModel, PyVEBlogPostPageModel, PyVEHomePageModel


class SEOTests(TestCase):
    def setUp(self):
        # Create a Wagtail home page
        self.root_page = Page.objects.get(id=1)
        self.home_page = PyVEHomePageModel(
            title='Home',
            slug='home-page',
        )
        self.root_page.add_child(instance=self.home_page)

        # Set it as the site root
        Site.objects.all().delete()  # Remove default site
        Site.objects.create(hostname='localhost', root_page=self.home_page, is_default_site=True, port=80)

    def test_homepage_seo_meta_tags(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

        # Check title
        self.assertContains(response, '<title>Python Venezuela - Comunidad Venezolana de Pythonistas</title>', html=True)

        # Check meta description
        self.assertContains(response, 'name="description"')

        # Check Open Graph tags
        self.assertContains(response, 'property="og:title"')
        self.assertContains(response, 'property="og:description"')
        self.assertContains(response, 'property="og:image"')

        # Check JSON-LD
        self.assertContains(response, 'type="application/ld+json"')
        self.assertContains(response, '"@type": "Organization"')

    def test_robots_txt(self):
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertIn('User-agent: *', response.content.decode())
        self.assertIn('Sitemap:', response.content.decode())

    def test_sitemap_xml(self):
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        self.assertIn('http://www.sitemaps.org/schemas/sitemap/0.9', response.content.decode())


class InternationalizationTests(TestCase):
    def setUp(self):
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(title='Home', slug='home-page'))
        Site.objects.all().delete()
        Site.objects.create(hostname='localhost', root_page=self.home, is_default_site=True, port=80)

    def test_language_configuration(self):
        self.assertTrue(settings.WAGTAIL_I18N_ENABLED)
        self.assertEqual(settings.WAGTAIL_CONTENT_LANGUAGES, settings.LANGUAGES)

    def test_homepage_uses_url_language(self):
        spanish = self.client.get('/', HTTP_ACCEPT_LANGUAGE='en')
        self.assertContains(spanish, '<html lang="es">')
        self.assertContains(spanish, 'Estamos construyendo algo increíble')

        english = self.client.get('/en/', HTTP_ACCEPT_LANGUAGE='es')
        self.assertContains(english, '<html lang="en">')
        self.assertContains(english, 'We are building something amazing')
        self.assertContains(english, 'action="/en/subscribers/new/?next=/en/"')
        self.assertContains(english, 'href="/en/"')
        self.assertContains(english, 'href="/en/blog/"')

    def test_language_selector_and_public_routes(self):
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

    def test_translated_pages_and_featured_posts(self):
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
