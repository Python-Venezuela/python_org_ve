"""Evita preguntar, en cada lista, si el sitio tiene páginas privadas.

Wagtail revisa wagtailcore_pageviewrestriction cada vez que una consulta usa
.public(), y otra vez al servir la página. Si no hay ninguna restricción, la
respuesta es la misma y el viaje a la base sobra.
"""

from wagtail.models import PageViewRestriction


class PrivacyLedger:
    """Recuerda si existe alguna página con clave o con login."""

    _known = False
    _any = False

    @classmethod
    def any(cls) -> bool:
        """Verdadero cuando hay al menos una restricción. La primera lectura queda guardada."""
        if not cls._known:
            cls._any = PageViewRestriction.objects.exists()
            cls._known = True
        return cls._any

    @classmethod
    def forget(cls, **kwargs) -> None:
        """Borra el recuerdo cuando alguien crea o quita una restricción."""
        cls._known = False

    @classmethod
    def only_public(cls, pages):
        """Deja la consulta como está si todo el sitio es público."""
        if cls.any():
            return pages.public()
        return pages


class PublicPageMixIn:
    """Las páginas del sitio no vuelven a buscar restricciones si no hay ninguna."""

    def get_view_restrictions(self):
        """Salta el recorrido de ancestros cuando el sitio no tiene páginas privadas."""
        if not PrivacyLedger.any():
            return PageViewRestriction.objects.none()
        return super().get_view_restrictions()
