"""Menú público armado con las páginas vivas de la portada.

Inicio y Blog quedan arriba. Comunidad lista las hijas que el editor dejó
en «Mostrar en menús», con el título y la URL de esa página en el idioma
de quien lee. No hay slugs fijos: si alguien renombra o reordena, el menú sigue.
"""

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.http import HttpRequest
from django.utils.translation import get_language
from wagtail.models import Page, Site

from pyve_web.pyve_site.core.privacy import PrivacyLedger
from pyve_web.pyve_site.models import JoinListPageModel, LegacyPageModel, PyVEBlogPageModel
from pyve_web.pyve_site.models.blog import JOIN_LIST_PATH


class NavigationLink:
    """Un enlace ya resuelto para esta petición."""

    def __init__(self, *, label: str, url: str, current: bool) -> None:
        """Guarda el texto, la URL y si es la página que está abierta."""
        self.label = label
        self.url = url
        self.current = current


class SiteMenu:
    """Inicio, Blog y las páginas de Comunidad para una petición."""

    def __init__(
        self,
        *,
        home_url: str,
        home_current: bool,
        blog_url: str,
        blog_current: bool,
        legacy_url: str,
        join_url: str,
        community: list[NavigationLink],
    ) -> None:
        """Guarda los enlaces tal como los pintan el encabezado, el pie y la portada."""
        self.home_url = home_url
        self.home_current = home_current
        self.blog_url = blog_url
        self.blog_current = blog_current
        self.legacy_url = legacy_url
        self.join_url = join_url
        self.community = community

    def community_current(self) -> bool:
        """Verdadero cuando la página abierta es una de Comunidad."""
        return any(link.current for link in self.community)


class SiteNavigation:
    """Arma el menú una vez por petición, con una sola lectura de las hijas.

    La portada localizada manda. Sus hijas públicas y en vivo se reparten
    entre el enlace del blog y el desplegable de Comunidad.
    """

    REQUEST_CACHE = 'pyve_site_navigation'

    @classmethod
    def menu(cls, *, request: HttpRequest | None) -> SiteMenu:
        """Devuelve el menú de esta petición. La segunda llamada no vuelve a la base."""
        if request is None:
            return cls.fallback_menu()
        remembered = getattr(request, cls.REQUEST_CACHE, None)
        if remembered is not None:
            return remembered
        home_page = cls.home_page(request=request)
        children = cls.public_children(home_page=home_page)
        types = ContentType.objects.get_for_models(
            PyVEBlogPageModel,
            LegacyPageModel,
            JoinListPageModel,
        )
        blog_page = cls.page_of_type(children=children, content_type_id=types[PyVEBlogPageModel].id)
        legacy_page = cls.page_of_type(children=children, content_type_id=types[LegacyPageModel].id)
        join_page = cls.page_of_type(children=children, content_type_id=types[JoinListPageModel].id)
        built = SiteMenu(
            home_url=cls.page_url(page=home_page, request=request, fallback=''),
            home_current=False,
            blog_url=cls.page_url(page=blog_page, request=request, fallback='blog/'),
            blog_current=False,
            legacy_url=cls.page_url(page=legacy_page, request=request, fallback='legado/'),
            join_url=cls.join_list_url(page=join_page, request=request),
            community=cls.community_links(children=children, blog_page=blog_page, request=request),
        )
        built.home_current = cls.is_current(request=request, url=built.home_url)
        built.blog_current = cls.is_current(request=request, url=built.blog_url)
        setattr(request, cls.REQUEST_CACHE, built)
        return built

    @classmethod
    def fallback_menu(cls) -> SiteMenu:
        """Menú mínimo cuando la plantilla no tiene petición, por ejemplo en un correo."""
        return SiteMenu(
            home_url=cls.conventional_path(path=''),
            home_current=False,
            blog_url=cls.conventional_path(path='blog/'),
            blog_current=False,
            legacy_url=cls.conventional_path(path='legado/'),
            join_url=JOIN_LIST_PATH,
            community=[],
        )

    @classmethod
    def community_links(
        cls,
        *,
        children: list[Page],
        blog_page: Page | None,
        request: HttpRequest,
    ) -> list[NavigationLink]:
        """Arma Comunidad con las hijas marcadas para menús, en el orden del árbol."""
        links: list[NavigationLink] = []
        for child in children:
            if blog_page is not None and child.pk == blog_page.pk:
                continue
            if not child.show_in_menus:
                continue
            url = child.get_url(request=request)
            if not url:
                continue
            links.append(
                NavigationLink(
                    label=child.title,
                    url=url,
                    current=cls.is_current(request=request, url=url),
                )
            )
        return links

    @classmethod
    def page_url(cls, *, page: Page | None, request: HttpRequest, fallback: str) -> str:
        """Usa la URL de Wagtail y, si la página no está, la ruta de siempre en este idioma."""
        if page is not None:
            url = page.get_url(request=request)
            if url:
                return url
        return cls.conventional_path(path=fallback)

    @staticmethod
    def public_children(*, home_page: Page | None) -> list[Page]:
        """Devuelve las hijas públicas y en vivo de la portada, en una sola consulta."""
        if home_page is None:
            return []
        return list(PrivacyLedger.only_public(home_page.get_children().live()))

    @classmethod
    def blog_among(cls, *, children: list[Page]) -> Page | None:
        """Saca el blog de las hijas que ya venían cargadas con la portada."""
        content_type_id = ContentType.objects.get_for_model(PyVEBlogPageModel).id
        return cls.page_of_type(children=children, content_type_id=content_type_id)

    @staticmethod
    def page_of_type(*, children: list[Page], content_type_id: int) -> Page | None:
        """Devuelve la hija de ese tipo, si ya venía en la lista de la portada."""
        for child in children:
            if child.content_type_id == content_type_id:
                return child
        return None

    @staticmethod
    def join_list_url(*, page: Page | None, request: HttpRequest) -> str:
        """La URL de la página de la lista. Si todavía no está publicada, queda /unirse/.

        No lleva prefijo de idioma: la página es la de español, al lado de la portada.
        """
        if page is not None:
            url = page.get_url(request=request)
            if url:
                return url
        return JOIN_LIST_PATH

    @staticmethod
    def home_page(*, request: HttpRequest | None) -> Page | None:
        """Devuelve la portada en el idioma de esta petición, si hay un sitio que coincida."""
        if request is None:
            return None
        site = Site.find_for_request(request=request)
        if site is None or site.root_page_id is None:
            return None
        # La base de la página alcanza para listar hijas. .specific volvería a leer la portada.
        return site.root_page.localized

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
        if request is None or not url or '#' in url:
            return False
        current_path = request.path.rstrip('/') or '/'
        target = url.rstrip('/') or '/'
        return current_path == target
