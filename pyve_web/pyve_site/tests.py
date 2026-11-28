"""Tests for public pages, SEO, and language switching."""

import json
import re
from datetime import date
from importlib.metadata import PackageNotFoundError, version
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import translation
from wagtail.images import get_image_model
from wagtail.models import Locale, Page, PageViewRestriction, Site

from pyve_web.pyve_site.models import PyVEBlogPageModel, PyVEBlogPostPageModel, PyVEHomePageModel


class SEOTests(TestCase):
    """The default home page exposes the tags a search engine reads."""

    def setUp(self) -> None:
        """Publishes a home page and makes it the default site."""
        self.root_page = Page.objects.get(id=1)
        self.home_page = PyVEHomePageModel(
            title='Home',
            slug='home-page',
        )
        self.root_page.add_child(instance=self.home_page)
        Site.objects.all().delete()
        Site.objects.create(hostname='localhost', root_page=self.home_page, is_default_site=True, port=80)

    def test_homepage_seo_meta_tags(self) -> None:
        """The home page has a title, a description, and social tags."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<title>Python Venezuela - Comunidad Venezolana de Pythonistas</title>', html=True)
        self.assertContains(response, 'name="description"')
        self.assertContains(response, 'property="og:title"')
        self.assertContains(response, 'property="og:description"')
        self.assertContains(response, 'property="og:image"')
        self.assertContains(response, 'type="application/ld+json"')
        self.assertContains(response, '"@type": "Organization"')

    def test_robots_txt(self) -> None:
        """robots.txt names a user agent and points at the sitemap."""
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertIn('User-agent: *', response.content.decode())
        self.assertIn('Sitemap:', response.content.decode())

    def test_sitemap_xml(self) -> None:
        """The sitemap uses the standard XML namespace."""
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        self.assertIn('http://www.sitemaps.org/schemas/sitemap/0.9', response.content.decode())


class PageSEOTests(TestCase):
    """Editor-supplied titles and descriptions win over the generated ones."""

    def setUp(self) -> None:
        """Publishes a home page, a blog, and one article on example.com."""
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
        """A campaign query does not replace the canonical article URL."""
        response = self.client.get('/blog/article/?utm_source=test')
        self.assertContains(response, '<title>Search title</title>', html=True)
        self.assertContains(response, '<meta name="description" content="Article description">', html=True)
        self.assertContains(response, '<link rel="canonical" href="https://www.example.com/blog/article/">', html=True)
        self.assertContains(response, '<meta property="og:url" content="https://www.example.com/blog/article/">', html=True)
        self.assertContains(response, '<meta property="og:title" content="Search title">', html=True)
        self.assertContains(response, '<meta property="og:type" content="article">', html=True)
        self.assertNotContains(response, 'name="keywords"')

    def test_home_editor_fields_are_not_overridden(self) -> None:
        """The home page uses the title and description written in the editor."""
        response = self.client.get('/')
        self.assertContains(response, '<title>Custom home title</title>', html=True)
        self.assertContains(response, '<meta name="description" content="Home description">', html=True)

    def test_shared_footer_shows_installed_version(self) -> None:
        """The footer shows the installed package version on the home page and on an article."""
        installed_version = version('python-venezuela')
        for path in ('/', '/blog/article/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, f'Python Venezuela · v{installed_version}')

    def test_footer_is_hidden_when_package_metadata_is_unavailable(self) -> None:
        """The footer stays quiet when the package metadata cannot be read."""
        with patch('pyve_web.pyve_site.templatetags.site_tags.version', side_effect=PackageNotFoundError):
            response = self.client.get('/')
        self.assertNotContains(response, 'Python Venezuela · v')

    def test_excerpt_fallback_and_safe_article_json(self) -> None:
        """A missing search description falls back to the excerpt, and the JSON stays inside its script tag."""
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
        """The featured image is the picture shared with the article."""
        with TemporaryDirectory(dir=settings.BASE_DIR) as media_root, override_settings(MEDIA_ROOT=media_root):
            image_data = (settings.PROJECT_DIR / 'static/pyve_web/assets/pyve_logo_256.png').read_bytes()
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
        """Hidden or unpublished translations are not offered as alternates."""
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
        """robots.txt points at the sitemap of the configured site."""
        response = self.client.get('/robots.txt')
        self.assertContains(response, 'Sitemap: https://www.example.com/sitemap.xml')


class InternationalizationTests(TestCase):
    """Spanish is the default language, and English lives under /en/."""

    def setUp(self) -> None:
        """Publishes a home page on localhost."""
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(title='Home', slug='home-page'))
        Site.objects.all().delete()
        Site.objects.create(hostname='localhost', root_page=self.home, is_default_site=True, port=80)

    def test_language_configuration(self) -> None:
        """Wagtail translates the same languages Django does."""
        self.assertTrue(settings.WAGTAIL_I18N_ENABLED)
        self.assertEqual(settings.WAGTAIL_CONTENT_LANGUAGES, settings.LANGUAGES)

    def test_homepage_uses_url_language(self) -> None:
        """The URL picks the language, not the browser's Accept-Language header."""
        spanish = self.client.get('/', HTTP_ACCEPT_LANGUAGE='en')
        self.assertContains(spanish, '<html lang="es">')
        self.assertContains(spanish, 'La comunidad pythonista venezolana está viva')

        english = self.client.get('/en/', HTTP_ACCEPT_LANGUAGE='es')
        self.assertContains(english, '<html lang="en">')
        self.assertContains(english, 'The Venezuelan Python community is alive')
        self.assertContains(english, 'action="/en/subscribers/new/?next=/en/"')
        self.assertContains(english, 'href="/en/"')
        self.assertContains(english, 'href="/en/blog/"')

    def test_language_selector_and_public_routes(self) -> None:
        """The language form switches between / and /en/, and ignores an off-site next URL."""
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
        """Each language lists its own featured posts and its own blog URL."""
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
