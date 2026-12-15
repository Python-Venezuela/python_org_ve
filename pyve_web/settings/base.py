"""Ajustes que comparten desarrollo y producción.

Cada entorno importa este archivo y después cambia la base de datos, el correo
y el almacenamiento que sí va a usar. El middleware del chequeo de salud va
primero, para responder la sonda antes de que Django decida si el encabezado
Host está permitido.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

if 'DJANGO_DEBUG' not in os.environ:
    load_dotenv()

PROJECT_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = PROJECT_DIR.parent


INSTALLED_APPS = [
    'wagtail.contrib.forms',
    'wagtail.contrib.redirects',
    'wagtail.contrib.sitemaps',
    'wagtail.locales',
    'django.contrib.sitemaps',
    'wagtail.embeds',
    'wagtail.sites',
    'wagtail.users',
    'wagtail.snippets',
    'wagtail.documents',
    'wagtail.images',
    'wagtail.search',
    'wagtail.admin',
    'wagtail',
    'modelcluster',
    'taggit',
    'django_filters',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',
    'debug_toolbar',
    'django_countries',
    'pyve_web.pyve_users',
    'pyve_web.pyve_subscribers',
    'pyve_web.pyve_site',
]

MIDDLEWARE = [
    'pyve_web.middleware.HealthcheckMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'pyve_web.middleware.LocaleShelfMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'debug_toolbar.middleware.DebugToolbarMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'wagtail.contrib.redirects.middleware.RedirectMiddleware',
]

INTERNAL_IPS = [
    '127.0.0.1',
]

ROOT_URLCONF = 'pyve_web.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            PROJECT_DIR / 'templates',
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.i18n',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'pyve_web.development_banner.development_banner',
                'pyve_web.pyve_subscribers.turnstile.turnstile_widget',
            ],
        },
    },
]

WSGI_APPLICATION = 'pyve_web.wsgi.application'

# Validación de contraseñas
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators

AUTH_USER_MODEL = 'pyve_users.PyVEUserModel'
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internacionalización
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = 'es'

LANGUAGES = [
    ('es', 'Español'),
    ('en', 'English'),
]
WAGTAIL_I18N_ENABLED = True
WAGTAIL_CONTENT_LANGUAGES = LANGUAGES

LOCALE_PATHS = [
    PROJECT_DIR / 'locale',
]

TIME_ZONE = 'America/Caracas'

USE_I18N = True
USE_TZ = True

STATICFILES_FINDERS = [
    'django.contrib.staticfiles.finders.FileSystemFinder',
    'django.contrib.staticfiles.finders.AppDirectoriesFinder',
]

STATICFILES_DIRS = [
    PROJECT_DIR.joinpath('static'),
]

STATIC_ROOT = BASE_DIR / 'static'
STATIC_URL = '/static/'

MEDIA_ROOT = BASE_DIR / 'media'
MEDIA_URL = '/media/'

# Almacenamiento por defecto
# https://docs.djangoproject.com/en/6.0/ref/settings/#std-setting-STORAGES
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

# Django corta en 1000 campos por formulario. En el editor de Wagtail una página
# complicada se pasa de ese tope.
DATA_UPLOAD_MAX_NUMBER_FIELDS = 10_000


# Búsqueda
# https://docs.wagtail.org/en/stable/topics/search/backends.html
WAGTAILSEARCH_BACKENDS = {
    'default': {
        'BACKEND': 'wagtail.search.backends.database',
    }
}

# Extensiones permitidas en la biblioteca de documentos.
# Si se quita, entra cualquier archivo, y eso es un riesgo cuando sube gente
# que no es de confianza.
# https://docs.wagtail.org/en/stable/advanced_topics/deploying.html#user-uploaded-files
WAGTAILDOCS_EXTENSIONS = ['csv', 'docx', 'key', 'odt', 'pdf', 'pptx', 'rtf', 'txt', 'xlsx', 'zip']


# CICD_ vale en desarrollo y en producción. Django sigue leyendo EMAIL_* y
# DEFAULT_FROM_EMAIL con los nombres que el framework espera.
CICD_PYVE_FROM_EMAIL = os.environ['CICD_PYVE_FROM_EMAIL']
DEFAULT_FROM_EMAIL = CICD_PYVE_FROM_EMAIL

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ['CICD_EMAIL_HOST']
EMAIL_PORT = os.environ['CICD_EMAIL_PORT']
EMAIL_HOST_USER = os.environ['CICD_EMAIL_HOST_USER']
EMAIL_HOST_PASSWORD = os.environ['CICD_EMAIL_HOST_PASSWORD']

CICD_DJANGO_ADMIN_URL_PATH = os.environ['CICD_DJANGO_ADMIN_URL_PATH']
CICD_WAGTAIL_ADMIN_URL_PATH = os.environ['CICD_WAGTAIL_ADMIN_URL_PATH']
EMAIL_USE_TLS = True

ADMINS = ['PyVE Admin <admin@python.org.ve>']
SERVER_EMAIL = 'no-reply@python.org.ve'

# Invitación pública al grupo de WhatsApp. No es un secreto.
# Si la variable viene vacía, el sitio y el correo de bienvenida omiten el bloque.
WHATSAPP_GROUP_DEFAULT = 'https://chat.whatsapp.com/CI73RpI4SOO0NoPU5jjXZN'
WHATSAPP_GROUP_URL = os.environ.get('WHATSAPP_GROUP_URL', WHATSAPP_GROUP_DEFAULT).strip()

# Invitación pública al grupo de Telegram. No es un secreto.
# Si la variable viene vacía, la portada omite el enlace.
TELEGRAM_GROUP_DEFAULT = 'https://t.me/python_venezuela'
TELEGRAM_GROUP_URL = os.environ.get('TELEGRAM_GROUP_URL', TELEGRAM_GROUP_DEFAULT).strip()

# Cloudflare Turnstile en el formulario de la lista. La pública va en el widget.
# El secreto solo sale hacia siteverify. Los dos nombres van con CICD_, igual
# que el correo: el deploy los copia del entorno de GitHub a las dos apps.
# Vacías las dos, dev y las pruebas omiten la verificación y dejan un aviso.
# Producción no omite: sin claves el alta se rechaza.
CICD_TURNSTILE_SITE_KEY = os.environ.get('CICD_TURNSTILE_SITE_KEY', '').strip()
CICD_TURNSTILE_SECRET_KEY = os.environ.get('CICD_TURNSTILE_SECRET_KEY', '').strip()
