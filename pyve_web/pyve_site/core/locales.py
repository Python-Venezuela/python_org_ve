"""Guarda los idiomas de Wagtail durante una petición.

El enrutado, el menú y el selector de idioma piden el mismo Locale varias veces.
Con dos idiomas en el sitio, leerlo de nuevo no cambia la respuesta.
"""

import contextvars

from wagtail.models import Locale

_request = contextvars.ContextVar('pyve_locale_request', default=None)


class LocaleShelf:
    """Los Locale ya leídos en esta petición, por código y por id."""

    def __init__(self) -> None:
        """Arranca vacío. Se llena la primera vez que alguien pide un idioma."""
        self.by_code: dict[str, Locale] = {}
        self.by_id: dict[int, Locale] = {}
        self.missing: set[str] = set()

    def remember(self, locale: Locale) -> None:
        """Deja el idioma a mano para el resto de la petición."""
        self.by_code[locale.language_code] = locale
        self.by_id[locale.pk] = locale

    def bind(self, request) -> contextvars.Token:
        """Cuelga este estante de la petición hasta que se suelte."""
        request.pyve_locale_shelf = self
        return _request.set(request)

    @staticmethod
    def unbind(token: contextvars.Token) -> None:
        """Suelta el estante al terminar la respuesta."""
        _request.reset(token)

    @classmethod
    def current(cls) -> 'LocaleShelf | None':
        """El estante de la petición que está en curso, si la hay."""
        request = _request.get()
        if request is None:
            return None
        return getattr(request, 'pyve_locale_shelf', None)

    @classmethod
    def install(cls) -> None:
        """Hace que Locale.objects.get reutilice lo que esta petición ya leyó."""
        if getattr(Locale.objects.__class__, '_pyve_shelf_installed', False):
            return
        original_get = Locale.objects.__class__.get

        def get(self, *args, **kwargs):
            """Devuelve el idioma guardado cuando la búsqueda es por código o por id."""
            shelf = LocaleShelf.current()
            if shelf is not None and not args and len(kwargs) == 1:
                if 'language_code' in kwargs:
                    code = kwargs['language_code']
                    if code in shelf.missing:
                        raise Locale.DoesNotExist
                    found = shelf.by_code.get(code)
                    if found is not None:
                        return found
                if 'pk' in kwargs or 'id' in kwargs:
                    found = shelf.by_id.get(kwargs.get('pk', kwargs.get('id')))
                    if found is not None:
                        return found
            try:
                locale = original_get(self, *args, **kwargs)
            except Locale.DoesNotExist:
                if shelf is not None and not args and list(kwargs) == ['language_code']:
                    shelf.missing.add(kwargs['language_code'])
                raise
            if shelf is not None:
                shelf.remember(locale)
            return locale

        Locale.objects.__class__.get = get
        Locale.objects.__class__._pyve_shelf_installed = True
