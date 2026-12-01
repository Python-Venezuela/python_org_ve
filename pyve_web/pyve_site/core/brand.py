"""Files from the brand set that the public site actually serves.

The full option sheet stays in pyve_branding. These names are the ones
the templates, the favicon, and the share image point at.
"""

from django.conf import settings
from django.templatetags.static import static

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


def email_wordmark_url() -> str:
    """Absolute URL of the navy wordmark, for mail clients that cannot see the site CSS."""
    base = settings.WAGTAILADMIN_BASE_URL.rstrip('/')
    return f'{base}{static(BRAND_WORDMARK_EMAIL)}'
