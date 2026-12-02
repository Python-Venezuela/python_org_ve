"""La contraseña del sitio de desarrollo no cierra la sonda ni la producción local."""

import os
from base64 import b64encode

from django.test import SimpleTestCase, override_settings

from pyve_web.middleware import place_after_health


class DevelopmentPasswordTests(SimpleTestCase):
    """Sin las variables el sitio sigue abierto. Con ellas, pide Basic auth."""

    def stack(self) -> list[str]:
        """La pila de pruebas, con la contraseña después de la sonda."""
        from django.conf import settings

        return place_after_health(middleware=list(settings.MIDDLEWARE))

    def token(self, username: str, password: str) -> str:
        """Arma el encabezado Authorization que mandaría el navegador."""
        raw = f'{username}:{password}'.encode()
        return f'Basic {b64encode(raw).decode()}'

    def test_open_when_the_password_is_not_set(self) -> None:
        """Sin usuario o sin contraseña no hay 401."""
        env = {'DEV_BASIC_AUTH_USER': '', 'DEV_BASIC_AUTH_PASSWORD': ''}
        with override_settings(MIDDLEWARE=self.stack()):
            with self.settings_env(env=env):
                response = self.client.get('/health/')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('WWW-Authenticate', response)

    def test_pages_ask_for_the_password(self) -> None:
        """Una página sin credenciales responde 401 y dice que es Basic."""
        with override_settings(MIDDLEWARE=self.stack()):
            with self.settings_env(env=self.closed()):
                response = self.client.get('/')
        self.assertEqual(response.status_code, 401)
        self.assertIn('Basic', response['WWW-Authenticate'])

    def test_wrong_password_is_rejected(self) -> None:
        """Una contraseña distinta también es 401."""
        with override_settings(MIDDLEWARE=self.stack()):
            with self.settings_env(env=self.closed()):
                response = self.client.get('/', HTTP_AUTHORIZATION=self.token(username='pyve', password='no'))
        self.assertEqual(response.status_code, 401)

    def test_right_password_gets_past_the_gate(self) -> None:
        """Las credenciales correctas no se quedan en 401."""
        with override_settings(MIDDLEWARE=self.stack()):
            with self.settings_env(env=self.closed()):
                response = self.client.get(
                    '/',
                    HTTP_HOST='localhost',
                    HTTP_AUTHORIZATION=self.token(username='pyve', password='secret'),
                )
        self.assertNotEqual(response.status_code, 401)

    def test_health_check_stays_open(self) -> None:
        """Fly puede llamar /health/ sin la contraseña."""
        with override_settings(MIDDLEWARE=self.stack()):
            with self.settings_env(env=self.closed()):
                response = self.client.get('/health/')
        self.assertEqual(response.status_code, 200)

    def test_wordmark_stays_open(self) -> None:
        """El logo del correo se abre sin la contraseña del sitio de desarrollo."""
        with override_settings(MIDDLEWARE=self.stack()):
            with self.settings_env(env=self.closed()):
                response = self.client.get('/brand/wordmark-navy.png')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('image/png'))

    def closed(self) -> dict[str, str]:
        """Usuario y contraseña con los que el sitio queda cerrado."""
        return {'DEV_BASIC_AUTH_USER': 'pyve', 'DEV_BASIC_AUTH_PASSWORD': 'secret'}

    def settings_env(self, env: dict[str, str]):
        """Fija las variables solo durante la petición."""
        return patch_env(env=env)


def patch_env(env: dict[str, str]):
    """Context manager corto para no importar patch en cada prueba."""
    from unittest.mock import patch

    return patch.dict(os.environ, env)
