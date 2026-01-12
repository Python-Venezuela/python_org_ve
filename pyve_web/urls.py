import os
from debug_toolbar.toolbar import debug_toolbar_urls
from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.contrib.sitemaps.views import sitemap
from wagtail.documents import urls as wagtaildocs_urls


def robots_txt(request):
    lines = [
        'User-agent: *',
        f'Disallow: /{os.environ["DJANGO_ADMIN_URL_PATH"]}/',
        f'Disallow: /{os.environ["WAGTAIL_ADMIN_URL_PATH"]}/',
        f'Sitemap: {request.build_absolute_uri("/sitemap.xml")}',
    ]
    return HttpResponse('\n'.join(lines), content_type='text/plain')


urlpatterns = [
    path(f'{os.environ["DJANGO_ADMIN_URL_PATH"]}/', admin.site.urls),
    path(f'{os.environ["WAGTAIL_ADMIN_URL_PATH"]}/', include(wagtailadmin_urls)),
    path('documents/', include(wagtaildocs_urls)),
    path('subscribers/', include('pyve_web.pyve_subscribers.urls', namespace='pyve_subscribers')),
    path('i18n/', include('django.conf.urls.i18n')),
    path('robots.txt', robots_txt),
    path('sitemap.xml', sitemap),
] + debug_toolbar_urls()


if settings.DEBUG:
    from django.conf.urls.static import static
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns

    # Serve static and media files from development server
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns = urlpatterns + [
    # For anything not caught by a more specific rule above, hand over to
    # Wagtail's page serving mechanism. This should be the last pattern in
    # the list:
    path('', include(wagtail_urls)),
    # Alternatively, if you want Wagtail pages to be served from a subpath
    # of your site, rather than the site root:
    #    path("pages/", include(wagtail_urls)),
]
