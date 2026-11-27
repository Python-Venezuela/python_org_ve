import logging
import os

import dj_database_url

from .base import *

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

logger.info('Starting production server...')

DEBUG = False
ENV = 'prod'
IS_PROD = True
IS_DEV = False

SECRET_KEY = os.environ['PROD_SECRET_KEY']

ALLOWED_HOSTS = ['www.python.org.ve']

APP_NAME = os.environ.get('FLY_APP_NAME')
if APP_NAME:
    ALLOWED_HOSTS += [f'{APP_NAME}.fly.dev']

DATABASES = {
    'default': dj_database_url.parse(
        os.environ['PROD_DATABASE_URL'],
        ssl_require=True,
    )
}

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_SUBJECT_PREFIX = '[PyVE ADMIN] '


WAGTAILADMIN_BASE_URL = 'https://www.python.org.ve'
WAGTAIL_SITE_NAME = '[PyVE] Python Venezuela'

CACHES = {
    'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'pyve-prod', 'TIMEOUT': 60 * 5}
}

CSRF_TRUSTED_ORIGINS = ['https://www.python.org.ve']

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
