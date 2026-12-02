"""Ajustes del sitio de desarrollo, en local y en la app de Fly de desarrollo.

Los hosts salen del entorno. Si no están definidos, el sitio solo
acepta localhost, igual que antes. Esa app elige este módulo con
DJANGO_SETTINGS_MODULE. La app de producción usa el otro módulo.
"""

import logging
import os

import dj_database_url

from pyve_web.middleware import place_after_health

from .base import *
from .http import DevelopmentHttpSettings

MIDDLEWARE = place_after_health(middleware=MIDDLEWARE)

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

logger.info('Starting development server...')

DEBUG = os.environ['DJANGO_DEBUG'] in ['True', 'true', '1', 'yes', 'y']

ENV = 'dev'
IS_PROD = False
IS_DEV = True

SECRET_KEY = os.environ['DEV_SECRET_KEY']

development_http = DevelopmentHttpSettings()
ALLOWED_HOSTS = development_http.allowed_hosts()

# sqlite, dejado aquí por si hace falta en local

# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

DATABASES = {
    'default': dj_database_url.parse(
        os.environ['DEV_DATABASE_URL'],
        ssl_require=True,
    )
}

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
EMAIL_SUBJECT_PREFIX = '[DEV PyVE ADMIN] '

# URL base del admin de Wagtail cuando hay que armar un enlace completo,
# por ejemplo en un correo. Sin /admin y sin barra al final.
WAGTAILADMIN_BASE_URL = development_http.admin_base_url()
WAGTAIL_SITE_NAME = '[PyVE DEV] Python Venezuela'

# Copia pública de pyve_branding. No es un secreto.
BRAND_PUBLIC_BASE_URL = 'https://pyve-dev.atl1.cdn.digitaloceanspaces.com/public/pyve_branding'

CSRF_TRUSTED_ORIGINS = development_http.csrf_trusted_origins()
proxy_ssl_header = development_http.proxy_ssl_header()
if proxy_ssl_header is not None:
    SECURE_PROXY_SSL_HEADER = proxy_ssl_header

if DEBUG:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }
else:
    STORAGES = {
        'default': {'BACKEND': 'storages.backends.s3boto3.S3Boto3Storage'},
        'staticfiles': {'BACKEND': 'storages.backends.s3boto3.S3Boto3Storage'},
    }
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'pyve-dev',
            'TIMEOUT': 60 * 5,
        }
    }

    AWS_STORAGE_BUCKET_NAME = os.environ['DEV_AWS_BUCKET']
    AWS_ACCESS_KEY_ID = os.environ['DEV_AWS_ACCESS_KEY_ID']
    AWS_SECRET_ACCESS_KEY = os.environ['DEV_AWS_SECRET_ACCESS_KEY']
    AWS_S3_ENDPOINT_URL = os.environ['DEV_AWS_ENDPOINT_URL']
    AWS_S3_FILE_OVERWRITE = False
    AWS_S3_USE_SSL = True
    AWS_S3_VERIFY = True
    AWS_S3_SIGNATURE_VERSION = 's3v4'


try:
    from .local import *
except ImportError:
    pass
