"""Rutas públicas del sitio de Python Venezuela.

/healthz/ también lo responde el middleware de pyve_web.middleware, antes de revisar el host.
La ruta queda aquí para que el camino forme parte del URLconf.
"""

import os

from debug_toolbar.toolbar import debug_toolbar_urls
from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path
from django.utils import translation
from django.views.i18n import set_language as django_set_language
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.contrib.sitemaps.views import sitemap
from wagtail.documents import urls as wagtaildocs_urls
from wagtail.models import Site

from pyve_web.health import HealthcheckView
from pyve_web.pyve_site.views import EventsICalFeedView


def robots_txt(request):
    """Indica a los buscadores las rutas administrativas y el sitemap del sitio."""
    site = Site.find_for_request(request)
    if site:
        sitemap_url = f'{site.root_url}/sitemap.xml'
    else:
        sitemap_url = request.build_absolute_uri('/sitemap.xml')
    lines = [
        'User-agent: *',
        f'Disallow: /{os.environ["DJANGO_ADMIN_URL_PATH"]}/',
        f'Disallow: /{os.environ["WAGTAIL_ADMIN_URL_PATH"]}/',
        f'Sitemap: {sitemap_url}',
    ]
    return HttpResponse(content='\n'.join(lines), content_type='text/plain')


def set_language(request):
    next_url = request.POST.get('next', request.GET.get('next', ''))
    # Las URLs de utilidad sin prefijo activan el idioma por defecto, aunque el next venga en inglés.
    source_language = translation.get_language_from_path(next_url) or settings.LANGUAGE_CODE
    with translation.override(source_language):
        return django_set_language(request)


urlpatterns = [
    path('healthz/', HealthcheckView.as_view(), name='healthcheck'),
    path(f'{os.environ["DJANGO_ADMIN_URL_PATH"]}/', admin.site.urls),
    path(f'{os.environ["WAGTAIL_ADMIN_URL_PATH"]}/', include(wagtailadmin_urls)),
    path('documents/', include(wagtaildocs_urls)),
    path('i18n/setlang/', set_language, name='set_language'),
    path('i18n/', include('django.conf.urls.i18n')),
    path('robots.txt', robots_txt),
    path('sitemap.xml', sitemap),
] + debug_toolbar_urls()


if settings.DEBUG:
    from django.conf.urls.static import static
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns

    # En desarrollo, Django sirve estáticos y media.
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += i18n_patterns(
    path('subscribers/', include('pyve_web.pyve_subscribers.urls', namespace='pyve_subscribers')),
    path('eventos/feed.ics', EventsICalFeedView.as_view(), name='pyve_events_ical'),
    # Lo que no agarró una regla de más arriba se lo queda Wagtail.
    # Tiene que ser el último patrón de la lista:
    path('', include(wagtail_urls)),
    prefix_default_language=False,
)
