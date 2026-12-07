"""Pruebas de la franja que avisa que este sitio no es producción."""

from django.http import HttpResponse
from django.test import TestCase, override_settings

from pyve_web.pyve_site.models import EventIndexPageModel
from pyve_web.pyve_site.tests.test_design import PublicSiteMixIn

BANNER = 'ENTORNO DE DESARROLLO — no es la versión de producción'
HOSTS = ['dev.python.org.ve', 'python.org.ve', 'www.python.org.ve', 'example.com', 'localhost']


class DevelopmentBannerTests(PublicSiteMixIn, TestCase):
    """La franja vive en la plantilla base y solo sale en el entorno de desarrollo."""

    def setUp(self) -> None:
        """Publica la portada y otra página que usa el mismo esqueleto."""
        self.home = self.make_home()
        index = self.home.add_child(instance=EventIndexPageModel(title='Eventos', slug='eventos'))
        index.save_revision().publish()

    def page(self, path: str, host: str) -> HttpResponse:
        """Pide una ruta con un host que Django deja pasar."""
        with override_settings(ALLOWED_HOSTS=HOSTS):
            return self.client.get(path=path, HTTP_HOST=host)

    def test_dev_host_shows_the_banner_above_the_header(self) -> None:
        """En dev.python.org.ve la franja sale, antes del encabezado."""
        response = self.page(path='/', host='dev.python.org.ve')
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn(BANNER, html)
        self.assertIn('role="status"', html)
        self.assertLess(html.index('class="dev-banner"'), html.index('class="site-header'))

    def test_the_banner_is_on_more_than_the_homepage(self) -> None:
        """La misma franja sale en otra página, porque está en el esqueleto."""
        response = self.page(path='/eventos/', host='dev.python.org.ve')
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn(BANNER, html)
        self.assertIn('Eventos', html)
        self.assertLess(html.index('class="dev-banner"'), html.index('class="site-header'))

    def test_production_hosts_do_not_show_the_banner(self) -> None:
        """python.org.ve y www se quedan sin la franja."""
        bare = self.page(path='/', host='python.org.ve')
        www = self.page(path='/', host='www.python.org.ve')
        self.assertEqual(bare.status_code, 200)
        self.assertEqual(www.status_code, 200)
        self.assertNotContains(response=bare, text=BANNER)
        self.assertNotContains(response=www, text=BANNER)
        self.assertNotContains(response=bare, text='class="dev-banner"')
        self.assertNotContains(response=www, text='class="dev-banner"')

    def test_an_unknown_host_does_not_show_the_banner(self) -> None:
        """Un host que no es de desarrollo tampoco la muestra."""
        response = self.page(path='/', host='example.com')
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response=response, text=BANNER)

    def test_production_settings_hide_the_banner_even_on_the_dev_host(self) -> None:
        """Con IS_DEV apagado, ni dev.python.org.ve muestra la franja."""
        with override_settings(IS_DEV=False, IS_PROD=True, ALLOWED_HOSTS=HOSTS):
            response = self.client.get(path='/', HTTP_HOST='dev.python.org.ve')
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response=response, text=BANNER)
