"""Menú público de las páginas que va a tener el hub de la comunidad.

Cada espacio trae el slug que debería usar la página cuando exista. Mientras
no esté publicada, el enlace cae en un ancla de la portada, no en una URL muerta.
"""

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.http import HttpRequest
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from wagtail.models import Page, Site

from pyve_web.pyve_site.core.privacy import PrivacyLedger
from pyve_web.pyve_site.models import PyVEBlogPageModel


class NavigationSlot:
    """Un destino que el encabezado y el pie ya saben cómo enlazar.

    ``slug`` es el que debería usar la página hija de la portada. Mientras no
    esté publicada, el espacio apunta al ``anchor`` de la portada.
    """

    def __init__(self, *, key: str, label: str, slug: str, anchor: str) -> None:
        """Guarda la clave, el texto que ve la gente y hacia dónde apunta."""
        self.key = key
        self.label = label
        self.slug = slug
        self.anchor = anchor


class NavigationLink:
    """Un espacio ya resuelto a una URL concreta para esta petición."""

    def __init__(self, *, key: str, label: str, url: str, current: bool) -> None:
        """Guarda la etiqueta y la URL tal como las pinta la plantilla."""
        self.key = key
        self.label = label
        self.url = url
        self.current = current


class SiteNavigation:
    """Arma los enlaces del hub con las páginas publicadas. Si faltan, usa el ancla de la portada.

    El encabezado, el pie y la portada piden estos mismos enlaces. El resultado
    se guarda en la petición para no calcularlo otra vez.
    """

    REQUEST_CACHE = 'pyve_site_navigation'

    HUB_SLOTS: tuple[NavigationSlot, ...] = (
        NavigationSlot(key='about', label=_('Acerca de'), slug='acerca', anchor='comunidad'),
        NavigationSlot(key='legacy', label=_('Legado'), slug='legado', anchor='comunidad'),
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
        """Devuelve cada espacio del hub. Si hay página publicada, esa gana; si no, va el ancla."""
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
        """Devuelve el blog publicado en este idioma, o la ruta de siempre, /blog/."""
        if request is not None:
            blog_page = cls.pages_for_request(request=request)['blog_page']
            if blog_page is not None:
                page_url = blog_page.get_url(request=request)
                if page_url:
                    return page_url
        return cls.conventional_path(path='blog/')

    @classmethod
    def pages_for_request(cls, *, request: HttpRequest) -> dict[str, object]:
        """Carga la portada y sus hijas públicas una sola vez, y las reutiliza."""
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
        """Devuelve las hijas públicas y en vivo de la portada, en una sola consulta."""
        if home_page is None:
            return []
        return list(PrivacyLedger.only_public(home_page.get_children().live()))

    @staticmethod
    def blog_among(*, children: list[Page]) -> Page | None:
        """Saca el blog de las hijas que ya venían cargadas con la portada."""
        content_type_id = ContentType.objects.get_for_model(PyVEBlogPageModel).id
        for child in children:
            if child.content_type_id == content_type_id:
                return child
        return None

    @staticmethod
    def home_page(*, request: HttpRequest | None) -> Page | None:
        """Devuelve la raíz del sitio en el idioma de esta petición, si hay un sitio que coincida."""
        if request is None:
            return None
        site = Site.find_for_request(request=request)
        if site is None or site.root_page_id is None:
            return None
        # La base de la página alcanza para listar hijas. .specific volvería a leer la portada.
        return site.root_page.localized

    @classmethod
    def url_for_slot(cls, *, slot: NavigationSlot, pages: dict, request: HttpRequest) -> str:
        """Usa la hija publicada con el slug del espacio, o un ancla de la portada."""
        child = pages['children'].get(slot.slug)
        if child is not None:
            page_url = child.get_url(request=request)
            if page_url:
                return page_url
        return cls.anchor_url(anchor=slot.anchor)

    @staticmethod
    def anchor_url(*, anchor: str) -> str:
        """Arma un ancla de la portada en el idioma que está usando quien lee."""
        return f'{SiteNavigation.conventional_path(path="")}#{anchor}'

    @staticmethod
    def conventional_path(*, path: str) -> str:
        """Arma una ruta pública en el idioma activo, con la barra al final."""
        language = get_language() or settings.LANGUAGE_CODE
        prefix = '' if language == settings.LANGUAGE_CODE else f'/{language}'
        cleaned = path.strip('/')
        if not cleaned:
            return f'{prefix}/' if prefix else '/'
        return f'{prefix}/{cleaned}/'

    @staticmethod
    def is_current(*, request: HttpRequest | None, url: str) -> bool:
        """Verdadero cuando la URL es esta misma ruta. Un ancla nunca queda como página actual."""
        if request is None or '#' in url:
            return False
        current_path = request.path.rstrip('/') or '/'
        target = url.rstrip('/') or '/'
        return current_path == target
