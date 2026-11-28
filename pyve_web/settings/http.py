"""Hosts, orígenes de CSRF y el encabezado del proxy de un sitio desplegado.

El Linode, con el módulo de producción, sigue sirviendo www.python.org.ve
cuando esas variables no están definidas. El staging de Fly usa el módulo
de desarrollo y pone ALLOWED_HOSTS y CSRF_TRUSTED_ORIGINS en
dev.python.org.ve. Fly mismo define FLY_APP_NAME, y ese hostname queda
disponible como respaldo.
"""

import os


class ProductionHttpSettings:
    """Lee del entorno los hosts públicos del sitio desplegado."""

    DEFAULT_ALLOWED_HOSTS = 'www.python.org.ve'
    DEFAULT_CSRF_ORIGINS = 'https://www.python.org.ve'
    DEFAULT_ADMIN_BASE_URL = 'https://www.python.org.ve'
    PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

    def split_csv(self, value: str) -> list[str]:
        """Parte un ajuste separado por comas y bota los pedazos vacíos."""
        return [item.strip() for item in value.split(',') if item.strip()]

    def csv_or_default(self, name: str, default: str) -> list[str]:
        """Usa el valor del entorno, o el de siempre si falta o viene en blanco."""
        raw = os.environ.get(name)
        if raw is None or not raw.strip():
            raw = default
        return self.split_csv(value=raw)

    def fly_hostname(self) -> str:
        """El hostname fly.dev de esta app, o una cadena vacía fuera de Fly."""
        app_name = os.environ.get('FLY_APP_NAME', '').strip()
        if not app_name:
            return ''
        return f'{app_name}.fly.dev'

    def allowed_hosts(self) -> list[str]:
        """Hosts que Django va a aceptar. El nombre fly.dev se suma solo en Fly."""
        hosts = self.csv_or_default(name='ALLOWED_HOSTS', default=self.DEFAULT_ALLOWED_HOSTS)
        fly_host = self.fly_hostname()
        if fly_host and fly_host not in hosts:
            hosts.append(fly_host)
        return hosts

    def csrf_trusted_origins(self) -> list[str]:
        """Orígenes que pueden enviar formularios, con el respaldo fly.dev cuando hay Fly."""
        origins = self.csv_or_default(name='CSRF_TRUSTED_ORIGINS', default=self.DEFAULT_CSRF_ORIGINS)
        fly_host = self.fly_hostname()
        if fly_host:
            origin = f'https://{fly_host}'
            if origin not in origins:
                origins.append(origin)
        return origins

    def admin_base_url(self) -> str:
        """URL base que Wagtail usa en los enlaces del admin. En staging apunta a dev.python.org.ve."""
        raw = os.environ.get('WAGTAILADMIN_BASE_URL', '').strip()
        if not raw:
            return self.DEFAULT_ADMIN_BASE_URL
        return raw

    def proxy_ssl_header(self) -> tuple[str, str] | None:
        """Confía en X-Forwarded-Proto cuando Fly, o una bandera explícita, termina el TLS.

        El Linode no define FLY_APP_NAME, así que aquí se queda apagado y el
        Caddy de ahora no cambia.
        """
        fly_app = os.environ.get('FLY_APP_NAME', '').strip()
        trust_proxy = os.environ.get('TRUST_PROXY_SSL', '').strip()
        if fly_app or trust_proxy == '1':
            return self.PROXY_SSL_HEADER
        return None


class DevelopmentHttpSettings(ProductionHttpSettings):
    """Hosts del despliegue de desarrollo. Sin entorno, se queda en localhost.

    Fly pone ALLOWED_HOSTS y CSRF_TRUSTED_ORIGINS para dev.python.org.ve.
    En la máquina local esas variables no están, y la lista sigue siendo
    127.0.0.1 y localhost.
    """

    DEFAULT_ALLOWED_HOSTS = '127.0.0.1,localhost'
    DEFAULT_CSRF_ORIGINS = ''
    DEFAULT_ADMIN_BASE_URL = 'https://dev.python.org.ve'
