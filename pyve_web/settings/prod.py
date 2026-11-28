"""Ajustes de producción del sitio en Linode y de la app de staging en Fly.

Los hosts y el encabezado del proxy salen del entorno. Si esas variables
no están definidas, el sitio sigue sirviendo www.python.org.ve como hoy
en el Linode.
"""

import logging
import os

import dj_database_url

from .base import *
from .http import ProductionHttpSettings

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

logger.info('Starting production server...')

DEBUG = False
ENV = 'prod'
IS_PROD = True
IS_DEV = False

SECRET_KEY = os.environ['PROD_SECRET_KEY']

production_http = ProductionHttpSettings()
ALLOWED_HOSTS = production_http.allowed_hosts()

DATABASES = {
    'default': dj_database_url.parse(
        os.environ['PROD_DATABASE_URL'],
        ssl_require=True,
    )
}

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_SUBJECT_PREFIX = '[PyVE ADMIN] '


WAGTAILADMIN_BASE_URL = production_http.admin_base_url()
WAGTAIL_SITE_NAME = '[PyVE] Python Venezuela'

CACHES = {
    'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'pyve-prod', 'TIMEOUT': 60 * 5}
}

CSRF_TRUSTED_ORIGINS = production_http.csrf_trusted_origins()
proxy_ssl_header = production_http.proxy_ssl_header()
if proxy_ssl_header is not None:
    SECURE_PROXY_SSL_HEADER = proxy_ssl_header

STORAGES = {
    'default': {'BACKEND': 'storages.backends.s3boto3.S3Boto3Storage'},
    'staticfiles': {'BACKEND': 'storages.backends.s3boto3.S3Boto3Storage'},
}

AWS_STORAGE_BUCKET_NAME = os.environ['PROD_AWS_BUCKET']
AWS_ACCESS_KEY_ID = os.environ['PROD_AWS_ACCESS_KEY_ID']
AWS_SECRET_ACCESS_KEY = os.environ['PROD_AWS_SECRET_ACCESS_KEY']
AWS_S3_ENDPOINT_URL = os.environ['PROD_AWS_ENDPOINT_URL']
AWS_S3_FILE_OVERWRITE = False
AWS_S3_USE_SSL = True
AWS_S3_VERIFY = True
AWS_S3_SIGNATURE_VERSION = 's3v4'

try:
    from .local import *
except ImportError:
    pass
