"""Arranca Gunicorn o Granian, en la máquina o dentro del contenedor.

El contenedor arranca Granian. El puerto, los procesos y los hilos salen
del entorno, para que Fly.io los cambie sin reconstruir la imagen. Las
migraciones y collectstatic se quedan en el comando de release: al
construir la imagen no están las credenciales de DigitalOcean Spaces.

Los comandos de dev y de prod fijan DJANGO_SETTINGS_MODULE y después
llaman al arranque que les toca. La imagen no elige el módulo.
"""

import argparse
import os
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence

DEFAULT_BIND_HOST = '127.0.0.1'
DOCKER_BIND_HOST = '0.0.0.0'
DEFAULT_PORT = 8000
DEFAULT_THREAD_COUNT = 2
MAX_WORKER_COUNT = 2
HEALTHCHECK_TIMEOUT_SECONDS = 4
WSGI_APPLICATION = 'pyve_web.wsgi:application'
DEV_SETTINGS_MODULE = 'pyve_web.settings.dev'
PROD_SETTINGS_MODULE = 'pyve_web.settings.prod'
PORT_ENV = 'PORT'
WORKERS_ENV = 'WEB_WORKERS'
THREADS_ENV = 'WEB_THREADS'
# La misma ruta que sirve pyve_web.health.HealthcheckView.
HEALTHCHECK_PATH = '/healthz/'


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
    """Prefiere WEB_WORKERS cuando está definido; si no, sigue el tope de CPU."""
    raw = positive_from_env(name=WORKERS_ENV)
    if raw is None:
        return worker_count()
    return raw


def configured_threads() -> int:
    """Prefiere WEB_THREADS cuando está definido; si no, dos hilos por proceso."""
    raw = positive_from_env(name=THREADS_ENV)
    if raw is None:
        return DEFAULT_THREAD_COUNT
    return raw


def configured_port() -> int:
    """Lee PORT. Fly y la sonda del contenedor usan ese mismo valor."""
    raw = os.environ.get(PORT_ENV, '').strip()
    if not raw:
        return DEFAULT_PORT
    port = int(raw)
    if not 1 <= port <= 65535:
        raise ValueError('PORT must be between 1 and 65535')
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


def use_dev_settings() -> None:
    """Apunta este proceso a pyve_web.settings.dev."""
    os.environ['DJANGO_SETTINGS_MODULE'] = DEV_SETTINGS_MODULE


def use_prod_settings() -> None:
    """Apunta este proceso a pyve_web.settings.prod."""
    os.environ['DJANGO_SETTINGS_MODULE'] = PROD_SETTINGS_MODULE


def run_manage(arguments: Sequence[str]) -> None:
    """Corre un comando de manage.py en el directorio de la aplicación."""
    run_command(command=['python', 'manage.py', *arguments])


def run_release() -> None:
    """Primero migra, y después publica los estáticos en el almacenamiento configurado.

    Las credenciales de DigitalOcean Spaces no están cuando se construye
    la imagen. Fly corre esto en una máquina temporal que ya tiene esos
    secretos, y solo después arranca los servidores.
    """
    run_manage(arguments=['migrate', '--noinput'])
    run_manage(arguments=['collectstatic', '--noinput'])


def healthcheck_status(port: int | None = None, timeout_seconds: float = HEALTHCHECK_TIMEOUT_SECONDS) -> int:
    """Devuelve 0 si /healthz/ responde 200, y 1 en cualquier otro caso."""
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
    """Arranca Granian en todas las interfaces."""
    run_server_cli(start=run_granian, default_host=DOCKER_BIND_HOST)


def cli_run_granian_dev() -> None:
    """Arranca Granian para el despliegue de desarrollo, en todas las interfaces."""
    use_dev_settings()
    cli_run_granian_wsgi_server_docker()


def cli_run_granian_prod() -> None:
    """Arranca Granian para producción, en todas las interfaces."""
    use_prod_settings()
    cli_run_granian_wsgi_server_docker()


def cli_run_release() -> None:
    """Migra y recoge los estáticos. Usa el módulo que ya tenga el entorno."""
    run_release()


def cli_run_release_dev() -> None:
    """Migra y recoge los estáticos con pyve_web.settings.dev."""
    use_dev_settings()
    run_release()


def cli_run_release_prod() -> None:
    """Migra y recoge los estáticos con pyve_web.settings.prod."""
    use_prod_settings()
    run_release()


def cli_run_healthcheck() -> None:
    """Sale en 0 si la ruta local de salud responde. El HEALTHCHECK de la imagen usa esto."""
    sys.exit(healthcheck_status())
