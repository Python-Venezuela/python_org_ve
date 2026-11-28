"""Public navigation for the pages the community hub will grow into.

Each slot has a slug the future page should use. Until that page is published,
the slot links to an anchor on the home page instead of a dead URL.
"""

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.http import HttpRequest
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from wagtail.models import Page, Site

from pyve_web.pyve_site.models import PyVEBlogPageModel


class NavigationSlot:
    """One destination the header and footer know how to link.

    ``slug`` is the slug the upcoming hub page should use as a child of the
    home page. Until that page is published, the slot links to ``anchor`` on
    the home page.
    """

    def __init__(self, *, key: str, label: str, slug: str, anchor: str) -> None:
        """Stores the slot key, the label readers see, and where it should point."""
        self.key = key
        self.label = label
        self.slug = slug
        self.anchor = anchor


class NavigationLink:
    """A slot resolved to a concrete URL for the current request."""

    def __init__(self, *, key: str, label: str, url: str, current: bool) -> None:
        """Stores the label and URL a template can render as-is."""
        self.key = key
        self.label = label
        self.url = url
        self.current = current


class SiteNavigation:
    """Builds hub links from live Wagtail pages, with homepage anchors as the fallback.

    The header, the footer, and the home page each ask for these links. The
    result is stored on the request so that work happens once.
    """

    REQUEST_CACHE = 'pyve_site_navigation'

    HUB_SLOTS: tuple[NavigationSlot, ...] = (
        NavigationSlot(key='about', label=_('Acerca de'), slug='acerca', anchor='comunidad'),
        NavigationSlot(
            key='conduct',
            label=_('Código de conducta'),
            slug='codigo-de-conducta',
            anchor='participar',
        ),
        NavigationSlot(
            key='contribute',
            label=_('Cómo contribuir'),
            slug='como-contribuir',
            anchor='participar',
        ),
        NavigationSlot(key='governance', label=_('Gobernanza'), slug='gobernanza', anchor='comunidad'),
        NavigationSlot(key='events', label=_('Eventos'), slug='eventos', anchor='encuentros'),
        NavigationSlot(key='organizers', label=_('Organizadores'), slug='organizadores', anchor='participar'),
        NavigationSlot(key='resources', label=_('Recursos'), slug='recursos', anchor='blog'),
    )

    @classmethod
    def hub_links(cls, *, request: HttpRequest | None) -> list[NavigationLink]:
        """Returns every hub slot, preferring a published child page over an anchor."""
        if request is None:
            return []
        pages = cls.pages_for_request(request=request)
        links: list[NavigationLink] = []
        for slot in cls.HUB_SLOTS:
            url = cls.url_for_slot(slot=slot, pages=pages, request=request)
            links.append(
                NavigationLink(
                    key=slot.key,
                    label=slot.label,
                    url=url,
                    current=cls.is_current(request=request, url=url),
                )
            )
        return links

    @classmethod
    def blog_url(cls, *, request: HttpRequest | None) -> str:
        """Returns the live blog in this language, or the usual /blog/ path."""
        if request is not None:
            blog_page = cls.pages_for_request(request=request)['blog_page']
            if blog_page is not None:
                page_url = blog_page.get_url(request=request)
                if page_url:
                    return page_url
        return cls.conventional_path(path='blog/')

    @classmethod
    def pages_for_request(cls, *, request: HttpRequest) -> dict[str, object]:
        """Loads the home page and its public children once, then reuses them."""
        remembered = getattr(request, cls.REQUEST_CACHE, None)
        if remembered is not None:
            return remembered
        home_page = cls.home_page(request=request)
        children = cls.public_children(home_page=home_page)
        remembered = {
            'home_page': home_page,
            'children': {page.slug: page for page in children},
            'blog_page': cls.blog_among(children=children),
        }
        setattr(request, cls.REQUEST_CACHE, remembered)
        return remembered

    @staticmethod
    def public_children(*, home_page: Page | None) -> list[Page]:
        """Returns the home page's live public children in one query."""
        if home_page is None:
            return []
        return list(home_page.get_children().live().public().select_related('locale'))

    @staticmethod
    def blog_among(*, children: list[Page]) -> Page | None:
        """Picks the blog out of the children already loaded for the home page."""
        content_type_id = ContentType.objects.get_for_model(PyVEBlogPageModel).id
        for child in children:
            if child.content_type_id == content_type_id:
                return child
        return None

    @staticmethod
    def home_page(*, request: HttpRequest | None) -> Page | None:
        """Returns the localized site root for this request, when a site matches."""
        if request is None:
            return None
        site = Site.find_for_request(request=request)
        if site is None or site.root_page_id is None:
            return None
        return site.root_page.localized.specific

    @classmethod
    def url_for_slot(cls, *, slot: NavigationSlot, pages: dict, request: HttpRequest) -> str:
        """Uses a published child with the slot slug, or a home page anchor."""
        child = pages['children'].get(slot.slug)
        if child is not None:
            page_url = child.get_url(request=request)
            if page_url:
                return page_url
        return cls.anchor_url(anchor=slot.anchor)

    @staticmethod
    def anchor_url(*, anchor: str) -> str:
        """Builds a home-page anchor in the language the reader is using."""
        return f'{SiteNavigation.conventional_path(path="")}#{anchor}'

    @staticmethod
    def conventional_path(*, path: str) -> str:
        """Builds a public path in the active language, with a trailing slash."""
        language = get_language() or settings.LANGUAGE_CODE
        prefix = '' if language == settings.LANGUAGE_CODE else f'/{language}'
        cleaned = path.strip('/')
        if not cleaned:
            return f'{prefix}/' if prefix else '/'
        return f'{prefix}/{cleaned}/'

    @staticmethod
    def is_current(*, request: HttpRequest | None, url: str) -> bool:
        """True when the URL is this path. Anchors are never marked current."""
        if request is None or '#' in url:
            return False
        current_path = request.path.rstrip('/') or '/'
        target = url.rstrip('/') or '/'
        return current_path == target
