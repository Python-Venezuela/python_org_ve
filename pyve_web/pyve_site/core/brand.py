"""Archivos de la marca que el sitio público sirve de verdad.

La hoja completa de opciones se queda en pyve_branding. Estos nombres
son los que usan las plantillas, el favicon y la imagen para compartir.
El wordmark del correo no pasa por el storage: una vista pública lo
entrega desde el PNG que está en el repositorio.
"""

from pathlib import Path

from django.conf import settings

BRAND_WORDMARK_NAVY = 'pyve_web/brand/wordmark-navy.svg'
BRAND_WORDMARK_WHITE = 'pyve_web/brand/wordmark-white.svg'
BRAND_WORDMARK_EMAIL = 'pyve_web/brand/wordmark-navy.png'
BRAND_SEAL_NAVY = 'pyve_web/brand/seal-navy.svg'
BRAND_SEAL_WHITE = 'pyve_web/brand/seal-white.svg'
BRAND_SEAL_ON_NAVY = 'pyve_web/brand/seal-on-navy.png'
BRAND_ICON_NAVY = 'pyve_web/brand/icon-navy.png'
BRAND_ICON_WHITE = 'pyve_web/brand/icon-white.png'
BRAND_APPLE_TOUCH = 'pyve_web/brand/apple-touch.png'
BRAND_OG_IMAGE = 'pyve_web/brand/og.png'

WORDMARK_EMAIL_FILENAME = 'wordmark-navy.png'
WORDMARK_EMAIL_PATH = f'/brand/{WORDMARK_EMAIL_FILENAME}'


def email_wordmark_file() -> Path:
    """PNG del wordmark en el repositorio, no en el storage de estáticos."""
    return Path(__file__).resolve().parents[2] / 'static' / 'pyve_web' / 'brand' / WORDMARK_EMAIL_FILENAME


def email_wordmark_url() -> str:
    """URL https absoluta del wordmark, sin firma y sin collectstatic.

    Sale de la base del sitio más /brand/wordmark-navy.png. Esa ruta
    lee el archivo comprometido, así que no caduca como una URL de Spaces.
    """
    base = settings.WAGTAILADMIN_BASE_URL.strip().rstrip('/')
    return f'{base}{WORDMARK_EMAIL_PATH}'
