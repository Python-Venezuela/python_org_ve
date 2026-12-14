"""IP del cliente cuando el sitio corre en Fly.io.

Fly escribe la IP real en el encabezado Fly-Client-IP y el proxy la pisa,
así que el visitante no puede falsificarla. Si ese encabezado no viene,
se usa REMOTE_ADDR. No se lee X-Forwarded-For: el cliente puede inventar
el primer valor.
"""

from __future__ import annotations

from django.http import HttpRequest

FLY_CLIENT_IP_HEADER = 'Fly-Client-IP'


class ClientIpResolver:
    """Saca la IP del cliente de una petición, con la regla de Fly."""

    def from_request(self, request: HttpRequest) -> str:
        """Devuelve Fly-Client-IP si trae algo, y si no REMOTE_ADDR.

        Un X-Forwarded-For armado por el cliente se ignora, esté solo o
        acompañando al encabezado de Fly.
        """
        fly_ip = request.headers.get(FLY_CLIENT_IP_HEADER, '')
        fly_ip = fly_ip.strip()
        if fly_ip:
            return fly_ip
        remote = request.META.get('REMOTE_ADDR', '')
        if not isinstance(remote, str):
            return ''
        return remote.strip()
