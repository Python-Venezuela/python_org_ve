"""Chequeo de salud para la sonda del contenedor y para Fly.io.

La respuesta no toca la base de datos. Fly llama esta ruta por la red
privada, a menudo con un encabezado Host que el sitio público no tiene
en la lista, así que el middleware responde antes de que Django revise
el host.
"""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse
from django.views import View

HEALTHCHECK_PATH = '/healthz/'
HEALTHCHECK_PATHS = (HEALTHCHECK_PATH, '/healthz')
HEALTHCHECK_BODY = 'ok'


class HealthcheckView(View):
    """Responde un ok pelado para que la sonda vea que el proceso está sirviendo."""

    def get(self, request: HttpRequest) -> HttpResponse:
        """Devuelve el cuerpo de la sonda. El request solo hace falta porque es un GET."""
        return HttpResponse(content=HEALTHCHECK_BODY, content_type='text/plain')


class HealthcheckMiddleware:
    """Responde /healthz/ antes de que corran las revisiones de host y de esquema."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Guarda el siguiente middleware de Django y la vista de la sonda."""
        self.get_response = get_response
        self.view = HealthcheckView.as_view()

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Sirve la sonda de una vez y deja pasar cualquier otro request."""
        if request.method == 'GET' and request.path in HEALTHCHECK_PATHS:
            return self.view(request)
        return self.get_response(request)
