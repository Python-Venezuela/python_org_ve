"""Middleware propio del sitio.

La sonda responde antes de que Django revise el host. La contraseña
del sitio de desarrollo va justo después. El estante de idiomas se
abre más adelante, cuando la petición ya pasó la sesión.
"""

import os
import secrets
from base64 import b64decode
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from pyve_web.health import HEALTHCHECK_PATHS, HealthcheckView
from pyve_web.pyve_site.core.brand import WORDMARK_EMAIL_PATH

REALM = 'PyVE dev'
USER_ENV = 'DEV_BASIC_AUTH_USER'
PASSWORD_ENV = 'DEV_BASIC_AUTH_PASSWORD'
HEALTH_MIDDLEWARE = 'pyve_web.middleware.HealthcheckMiddleware'
GATE_MIDDLEWARE = 'pyve_web.middleware.DevelopmentBasicAuthMiddleware'


def place_after_health(middleware: list[str]) -> list[str]:
    """Pone la contraseña justo después de la sonda, o al frente si no está."""
    if GATE_MIDDLEWARE in middleware:
        return list(middleware)
    if HEALTH_MIDDLEWARE in middleware:
        index = middleware.index(HEALTH_MIDDLEWARE) + 1
        return [*middleware[:index], GATE_MIDDLEWARE, *middleware[index:]]
    return [GATE_MIDDLEWARE, *middleware]


class HealthcheckMiddleware:
    """Responde /health/ antes de que corran las revisiones de host y de esquema."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda el siguiente middleware de Django y la vista de la sonda."""
        self.get_response = get_response
        self.view = HealthcheckView.as_view()

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Sirve la sonda de una vez y deja pasar cualquier otro request."""
        if request.method == 'GET' and request.path in HEALTHCHECK_PATHS:
            return self.view(request)
        return self.get_response(request)


class DevelopmentBasicAuthMiddleware:
    """Pide usuario y contraseña antes de servir el sitio de desarrollo."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda el siguiente middleware de Django."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Deja pasar el wordmark del correo, o si no hay contraseña, o si las credenciales coinciden."""
        if is_public_wordmark(path=request.path):
            return self.get_response(request)
        expected = configured_credentials()
        if expected is None or credentials_match(header=request.META.get('HTTP_AUTHORIZATION', ''), expected=expected):
            return self.get_response(request)
        response = HttpResponse(content='Authentication required', status=401, content_type='text/plain')
        response['WWW-Authenticate'] = f'Basic realm="{REALM}"'
        return response


class LocaleShelfMiddleware:
    """Abre un estante de idiomas nuevo para cada petición."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda el siguiente middleware, como cualquier otro de Django."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Activa el estante mientras se arma la respuesta y lo suelta al terminar."""
        from pyve_web.pyve_site.core.locales import LocaleShelf

        token = LocaleShelf().bind(request=request)
        try:
            return self.get_response(request)
        finally:
            LocaleShelf.unbind(token=token)


def is_public_wordmark(path: str) -> bool:
    """El PNG del correo no pide la contraseña del sitio de desarrollo."""
    return path.rstrip('/') == WORDMARK_EMAIL_PATH.rstrip('/')


def configured_credentials() -> tuple[str, str] | None:
    """Lee el usuario y la contraseña. None si el sitio no está cerrado."""
    username = os.environ.get(USER_ENV, '').strip()
    password = os.environ.get(PASSWORD_ENV, '')
    if not username or not password:
        return None
    return username, password


def credentials_match(header: str, expected: tuple[str, str]) -> bool:
    """Compara el encabezado Basic con el usuario y la contraseña esperados."""
    presented = decode_basic_header(header=header)
    if presented is None:
        return False
    username, password = presented
    expected_username, expected_password = expected
    username_ok = secrets.compare_digest(username, expected_username)
    password_ok = secrets.compare_digest(password, expected_password)
    return username_ok and password_ok


def decode_basic_header(header: str) -> tuple[str, str] | None:
    """Saca usuario y contraseña de un encabezado Authorization Basic."""
    scheme, _, encoded = header.partition(' ')
    if scheme.lower() != 'basic' or not encoded.strip():
        return None
    try:
        decoded = b64decode(encoded.strip(), validate=True).decode('utf-8')
    except (ValueError, UnicodeDecodeError):
        return None
    username, separator, password = decoded.partition(':')
    if not separator:
        return None
    return username, password
