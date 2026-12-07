"""Arranca Gunicorn o Granian, en la máquina o dentro del contenedor.

El contenedor arranca Granian. El puerto, los procesos y los hilos salen
del entorno, para que Fly.io los cambie sin reconstruir la imagen. Las
migraciones se quedan en el comando de release: al construir la imagen
no están las credenciales de DigitalOcean Spaces. collectstatic, en ese
mismo comando, corre solo cuando CICD_COLLECT_STATIC viene en true, 1 o
yes. Si no viene así, se queda quieto.

Estos comandos no eligen el módulo de Django. El despliegue define
DJANGO_SETTINGS_MODULE. Si no está, manage.py y wsgi.py usan dev.
El deploy de Fly vive en pyve_cicd.flyio, no aquí.
"""

import argparse
import logging
import os
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence

logger = logging.getLogger(__name__)

DEFAULT_BIND_HOST = '127.0.0.1'
DOCKER_BIND_HOST = '0.0.0.0'
DEFAULT_PORT = 8000
DEFAULT_THREAD_COUNT = 2
MAX_WORKER_COUNT = 2
HEALTHCHECK_TIMEOUT_SECONDS = 4
WSGI_APPLICATION = 'pyve_web.wsgi:application'
PORT_ENV = 'CICD_PORT'
WORKERS_ENV = 'CICD_WEB_WORKERS'
THREADS_ENV = 'CICD_WEB_THREADS'
COLLECT_STATIC_ENV = 'CICD_COLLECT_STATIC'
# true, 1 o yes, en mayúsculas o minúsculas, piden collectstatic.
COLLECT_STATIC_TRUE_VALUES = ('true', '1', 'yes')
# La misma ruta que sirve pyve_web.health.HealthcheckView.
HEALTHCHECK_PATH = '/health/'


def worker_count() -> int:
    """Un proceso por CPU, y nunca más de dos."""
    cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)
    available = cpu_count() or os.cpu_count() or 1
    return min(MAX_WORKER_COUNT, available)


def positive_from_env(name: str) -> int | None:
    """Lee un entero positivo del entorno, o None si no está definido."""
    raw = os.environ.get(name, '').strip()
    if not raw:
        return None
    value = int(raw)
    if value < 1:
        raise ValueError(f'{name} must be at least 1')
    return value


def configured_workers() -> int:
    """Prefiere CICD_WEB_WORKERS cuando está definido; si no, sigue el tope de CPU."""
    raw = positive_from_env(name=WORKERS_ENV)
    if raw is None:
        return worker_count()
    return raw


def configured_threads() -> int:
    """Prefiere CICD_WEB_THREADS cuando está definido; si no, dos hilos por proceso."""
    raw = positive_from_env(name=THREADS_ENV)
    if raw is None:
        return DEFAULT_THREAD_COUNT
    return raw


def configured_port() -> int:
    """Lee CICD_PORT. La sonda del contenedor usa ese mismo valor."""
    raw = os.environ.get(PORT_ENV, '').strip()
    if not raw:
        return DEFAULT_PORT
    port = int(raw)
    if not 1 <= port <= 65535:
        raise ValueError('CICD_PORT must be between 1 and 65535')
    return port


def bracket_ipv6(host: str) -> str:
    """Gunicorn quiere una dirección IPv6 escrita como [::1]."""
    if ':' in host and not host.startswith('['):
        return f'[{host}]'
    return host


def gunicorn_command(host: str, port: int, workers: int, threads: int) -> list[str]:
    """Argumentos de Gunicorn sirviendo la aplicación WSGI de Wagtail."""
    return [
        'gunicorn',
        '--bind',
        f'{bracket_ipv6(host=host)}:{port}',
        '--workers',
        str(workers),
        '--worker-class',
        'gthread',
        '--threads',
        str(threads),
        WSGI_APPLICATION,
    ]


def granian_command(host: str, port: int, workers: int, threads: int) -> list[str]:
    """Argumentos de Granian. Los hilos de aquí son los hilos bloqueantes de WSGI."""
    return [
        'granian',
        '--host',
        host,
        '--port',
        str(port),
        '--interface',
        'wsgi',
        '--workers',
        str(workers),
        '--blocking-threads',
        str(threads),
        WSGI_APPLICATION,
    ]


def run_command(command: Sequence[str]) -> None:
    """Corre un comando y falla si el proceso sale con error."""
    subprocess.run(command, check=True)


def parse_server_args(default_host: str) -> argparse.Namespace:
    """Lee --host, --port, --workers y --threads. El entorno llena lo que falte."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default=default_host)
    parser.add_argument('--port', type=int, default=configured_port())
    parser.add_argument('--workers', type=int, default=None)
    parser.add_argument('--threads', type=int, default=configured_threads())
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('port must be between 1 and 65535')
    if args.workers is not None and args.workers < 1:
        parser.error('workers must be at least 1')
    if args.threads < 1:
        parser.error('threads must be at least 1')
    return args


def run_gunicorn(host: str, port: int, workers: int | None, threads: int) -> None:
    """Arranca Gunicorn con el worker gthread."""
    count = configured_workers() if workers is None else workers
    run_command(command=gunicorn_command(host=host, port=port, workers=count, threads=threads))


def run_granian(host: str, port: int, workers: int | None, threads: int) -> None:
    """Arranca Granian en modo WSGI."""
    count = configured_workers() if workers is None else workers
    run_command(command=granian_command(host=host, port=port, workers=count, threads=threads))


def run_server_cli(start: Callable[..., None], default_host: str) -> None:
    """Lee la línea de comandos y arranca el servidor elegido."""
    args = parse_server_args(default_host=default_host)
    start(host=args.host, port=args.port, workers=args.workers, threads=args.threads)


def run_manage(arguments: Sequence[str]) -> None:
    """Corre un comando de manage.py en el directorio de la aplicación."""
    run_command(command=['python', 'manage.py', *arguments])


class Release:
    """El paso de release: migra siempre, y recoge estáticos solo si se pide."""

    @staticmethod
    def collect_static_enabled() -> bool:
        """True cuando CICD_COLLECT_STATIC es true, 1 o yes, sin importar las mayúsculas."""
        raw = os.environ.get(key=COLLECT_STATIC_ENV, default='')
        return raw.strip().lower() in COLLECT_STATIC_TRUE_VALUES

    @classmethod
    def run(cls) -> None:
        """Migra. Corre collectstatic solo con la bandera prendida, y deja constancia en el log."""
        run_manage(arguments=['migrate', '--noinput'])
        if not cls.collect_static_enabled():
            logger.info('collectstatic no corre. CICD_COLLECT_STATIC no es true, 1 ni yes.')
            return
        run_manage(arguments=['collectstatic', '--noinput'])
        logger.info('collectstatic sí corrió.')


def run_release() -> None:
    """Migra, y publica los estáticos solo si CICD_COLLECT_STATIC lo pide.

    GitHub Actions corre esto antes de fly deploy, con los secretos del
    entorno development o production. La imagen no los trae, y Fly no
    lanza una máquina de release para hacerlo. La bandera acepta true,
    1 o yes, da igual las mayúsculas. El workflow la manda en true.
    """
    logging.basicConfig(level=logging.INFO)
    Release.run()


def healthcheck_status(port: int | None = None, timeout_seconds: float = HEALTHCHECK_TIMEOUT_SECONDS) -> int:
    """Devuelve 0 si /health/ responde 200, y 1 en cualquier otro caso."""
    listen_port = configured_port() if port is None else port
    url = f'http://127.0.0.1:{listen_port}{HEALTHCHECK_PATH}'
    request = urllib.request.Request(url=url, method='GET')
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            if response.status != 200:
                return 1
    except (urllib.error.URLError, TimeoutError, OSError):
        return 1
    return 0


def cli_run_wsgi_server() -> None:
    """Arranca Gunicorn en la máquina local."""
    run_server_cli(start=run_gunicorn, default_host=DEFAULT_BIND_HOST)


def cli_run_wsgi_server_docker() -> None:
    """Arranca Gunicorn en todas las interfaces."""
    run_server_cli(start=run_gunicorn, default_host=DOCKER_BIND_HOST)


def cli_run_granian_wsgi_server() -> None:
    """Arranca Granian en la máquina local."""
    run_server_cli(start=run_granian, default_host=DEFAULT_BIND_HOST)


def cli_run_granian_wsgi_server_docker() -> None:
    """Arranca Granian en todas las interfaces. Es el comando del contenedor."""
    run_server_cli(start=run_granian, default_host=DOCKER_BIND_HOST)


def cli_run_release() -> None:
    """Migra, y recoge los estáticos solo si CICD_COLLECT_STATIC lo pide."""
    run_release()


def cli_run_healthcheck() -> None:
    """Sale en 0 si la ruta local de salud responde. El HEALTHCHECK de la imagen usa esto."""
    sys.exit(healthcheck_status())
