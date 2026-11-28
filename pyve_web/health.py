"""Vista de la sonda /healthz/.

La respuesta no toca la base de datos. El middleware que la sirve
antes de revisar el host está en pyve_web.middleware.
"""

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
