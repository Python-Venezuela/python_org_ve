"""Tope de envíos del formulario de la lista, por IP.

La ventana es fija: el primer envío abre la hora con cache.add y los
siguientes suman con cache.incr. Los dos son atómicos en el backend.
El timeout de la clave es el de la ventana, no el TIMEOUT corto que
dev y prod le ponen a la caché por defecto.
"""

from __future__ import annotations

from django.core.cache import cache

SIGNUP_RATE_LIMIT = 5
SIGNUP_RATE_WINDOW_SECONDS = 60 * 60
SIGNUP_RATE_CACHE_PREFIX = 'pyve-signup-rate'


class SignupRateLimiter:
    """Cuenta intentos de una IP y dice si todavía caben en la hora."""

    def cache_key(self, client_ip: str) -> str:
        """Clave de la ventana de esta IP. Las que vienen vacías comparten una."""
        label = client_ip.strip() or 'desconocida'
        return f'{SIGNUP_RATE_CACHE_PREFIX}:{label}'

    def allow(self, client_ip: str) -> bool:
        """Anota el intento. Devuelve True si este envío no pasa de cinco en la hora.

        Si la clave se vence entre el add y el incr, se abre otra ventana.
        """
        key = self.cache_key(client_ip)
        if cache.add(key, 1, timeout=SIGNUP_RATE_WINDOW_SECONDS):
            return True
        try:
            count = cache.incr(key)
        except ValueError:
            if cache.add(key, 1, timeout=SIGNUP_RATE_WINDOW_SECONDS):
                return True
            count = cache.incr(key)
        return int(count) <= SIGNUP_RATE_LIMIT
