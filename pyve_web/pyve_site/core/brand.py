"""Archivos de la marca que el sitio público sirve de verdad.

La hoja completa de opciones se queda en pyve_branding. Estos nombres
son los que usan las plantillas, el favicon y la imagen para compartir.
El wordmark del correo no sale del sitio: se carga de la copia pública
de esa carpeta, en el bucket del entorno.
"""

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

# Wordmark horizontal azul marino, relativo a pyve_branding/.
EMAIL_WORDMARK_RELATIVE = 'horizontal/pyve-stacked-right-navy-80.png'


def email_wordmark_url() -> str:
    """URL https del wordmark del correo, en el bucket público de este entorno."""
    base = settings.BRAND_PUBLIC_BASE_URL.strip().rstrip('/')
    return f'{base}/{EMAIL_WORDMARK_RELATIVE}'
