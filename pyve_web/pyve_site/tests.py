from django.test import TestCase
from wagtail.models import Page, Site

from pyve_web.pyve_site.models import PyVEHomePageModel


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
        self.assertContains(response, '<title>Python Venezuela - Próximamente</title>')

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
