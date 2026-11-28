"""Contraseña HTTP para el despliegue de desarrollo.

Fly define DEV_BASIC_AUTH_USER y DEV_BASIC_AUTH_PASSWORD. Si falta
cualquiera de las dos, el middleware no hace nada y el checkout local
sigue abierto. La sonda /healthz/ queda delante y no pide contraseña,
para que Fly pueda revisar la máquina.
"""

import os
import secrets
from base64 import b64decode
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

REALM = 'PyVE dev'
USER_ENV = 'DEV_BASIC_AUTH_USER'
PASSWORD_ENV = 'DEV_BASIC_AUTH_PASSWORD'
HEALTH_MIDDLEWARE = 'pyve_web.health.HealthcheckMiddleware'
GATE_MIDDLEWARE = 'pyve_web.basic_auth.DevelopmentBasicAuthMiddleware'


def place_after_health(middleware: list[str]) -> list[str]:
    """Pone la contraseña justo después de la sonda, o al frente si no está."""
    if GATE_MIDDLEWARE in middleware:
        return list(middleware)
    if HEALTH_MIDDLEWARE in middleware:
        index = middleware.index(HEALTH_MIDDLEWARE) + 1
        return [*middleware[:index], GATE_MIDDLEWARE, *middleware[index:]]
    return [GATE_MIDDLEWARE, *middleware]


class DevelopmentBasicAuthMiddleware:
    """Pide usuario y contraseña antes de servir el sitio de desarrollo."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda el siguiente middleware de Django."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Deja pasar si no hay contraseña configurada o si las credenciales coinciden."""
        expected = configured_credentials()
        if expected is None or credentials_match(header=request.META.get('HTTP_AUTHORIZATION', ''), expected=expected):
            return self.get_response(request)
        response = HttpResponse(content='Authentication required', status=401, content_type='text/plain')
        response['WWW-Authenticate'] = f'Basic realm="{REALM}"'
        return response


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
