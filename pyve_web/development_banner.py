"""Franja del encabezado que avisa cuando este sitio no es producción.

El despliegue de desarrollo carga pyve_web.settings.dev y deja IS_DEV
en verdadero. El de producción carga pyve_web.settings.prod y lo deja
en falso. Esos dos módulos ya los elige cada app de Fly. Si el ajuste
no está, o el host es el de producción o uno desconocido, no se pinta nada.
"""

from django.conf import settings
from django.http import HttpRequest
from django.http.request import split_domain_port

from pyve_web.settings.http import DevelopmentHttpSettings

# Hosts del sitio de desarrollo. localhost es la máquina de quien programa.
DEVELOPMENT_HOSTS = frozenset({'dev.python.org.ve', 'localhost', '127.0.0.1'})

# Estos nunca llevan la franja, aunque el ajuste de desarrollo esté encendido.
PRODUCTION_HOSTS = frozenset({'python.org.ve', 'www.python.org.ve'})


class DevelopmentBanner:
    """Decide si la plantilla base muestra el aviso de entorno de desarrollo."""

    def hostname(self, request: HttpRequest) -> str:
        """Devuelve el host de la petición, sin puerto."""
        domain, _port = split_domain_port(host=request.get_host())
        return domain

    def allowed_hosts(self) -> frozenset[str]:
        """Hosts de desarrollo, y el nombre fly.dev si Fly lo inyectó en esta app."""
        names = set(DEVELOPMENT_HOSTS)
        fly_host = DevelopmentHttpSettings().fly_hostname()
        if fly_host:
            names.add(fly_host.lower())
        return frozenset(names)

    def visible(self, request: HttpRequest) -> bool:
        """Verdadero solo en el despliegue de desarrollo y en un host de ese entorno.

        Producción (IS_DEV falso o ausente) se queda sin franja. Un host
        de python.org.ve, o uno que no conocemos, tampoco la muestra.
        """
        if not bool(getattr(settings, 'IS_DEV', False)):
            return False
        host = self.hostname(request=request)
        if host in PRODUCTION_HOSTS:
            return False
        return host in self.allowed_hosts()

    def context(self, request: HttpRequest) -> dict[str, bool]:
        """Pone la bandera en la plantilla. No consulta la base de datos."""
        return {'show_development_banner': self.visible(request=request)}


def development_banner(request: HttpRequest) -> dict[str, bool]:
    """Context processor que Django llama en cada render."""
    return DevelopmentBanner().context(request=request)
