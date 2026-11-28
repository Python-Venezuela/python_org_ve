"""Arranca Gunicorn o Granian, en la máquina o dentro del contenedor.

El contenedor arranca Granian. El puerto, los procesos y los hilos salen
del entorno, para que Fly.io los cambie sin reconstruir la imagen. Las
migraciones y collectstatic se quedan en el comando de release: al
construir la imagen no están las credenciales de DigitalOcean Spaces.

Estos comandos no eligen el módulo de Django. El despliegue define
DJANGO_SETTINGS_MODULE. Si no está, manage.py y wsgi.py usan dev.

GitHub Actions lo llama como `uv run run_fly_deploy`. Elige
fly.dev.toml o fly.prod.toml según el evento y la rama, y luego
ejecuta flyctl. No hay script de bash en el workflow.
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
PORT_ENV = 'PORT'
FLY_DEV_CONFIG = 'fly.dev.toml'
FLY_PROD_CONFIG = 'fly.prod.toml'
FLY_DEV_REF = 'refs/heads/dev'
FLY_PROD_REF = 'refs/heads/main'
FLY_DEV_TARGET = 'development'
FLY_PROD_TARGET = 'production'
FLY_TOKEN_ENV = 'FLY_API_TOKEN'
FLY_PROD_TOKEN_ENV = 'FLY_API_TOKEN_PROD'
FLY_TARGET_ENV = 'FLY_DEPLOY_TARGET'
GITHUB_EVENT_ENV = 'GITHUB_EVENT_NAME'
GITHUB_REF_ENV = 'GITHUB_REF'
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
    """Arranca Granian en todas las interfaces. Es el comando del contenedor."""
    run_server_cli(start=run_granian, default_host=DOCKER_BIND_HOST)


def cli_run_release() -> None:
    """Migra y recoge los estáticos con el módulo que ya tenga el entorno."""
    run_release()


def cli_run_healthcheck() -> None:
    """Sale en 0 si la ruta local de salud responde. El HEALTHCHECK de la imagen usa esto."""
    sys.exit(healthcheck_status())


def fly_deploy_target() -> str:
    """Un push siempre es desarrollo. A mano se usa FLY_DEPLOY_TARGET."""
    event_name = os.environ.get(GITHUB_EVENT_ENV, '').strip()
    if event_name == 'push':
        return FLY_DEV_TARGET
    return os.environ.get(FLY_TARGET_ENV, '').strip() or FLY_DEV_TARGET


def fly_deploy_plan() -> tuple[str, str]:
    """Devuelve el archivo de Fly y el nombre del secreto que hay que usar.

    Desarrollo solo desde la rama dev. Producción solo a mano y desde main.
    """
    event_name = os.environ.get(GITHUB_EVENT_ENV, '').strip()
    git_ref = os.environ.get(GITHUB_REF_ENV, '').strip()
    target = fly_deploy_target()
    if target == FLY_DEV_TARGET:
        if git_ref != FLY_DEV_REF:
            raise SystemExit(f'Desarrollo solo se despliega desde la rama dev. Llegó {git_ref}.')
        return FLY_DEV_CONFIG, FLY_TOKEN_ENV
    if target == FLY_PROD_TARGET:
        if event_name != 'workflow_dispatch':
            raise SystemExit('Producción no se despliega con un push.')
        if git_ref != FLY_PROD_REF:
            raise SystemExit(f'Producción solo se despliega desde la rama main. Llegó {git_ref}.')
        return FLY_PROD_CONFIG, FLY_PROD_TOKEN_ENV
    raise SystemExit(f'Destino desconocido: {target}')


def cli_run_fly_deploy() -> None:
    """Despliega la app de Fly que corresponde al evento de GitHub.

    GitHub Actions lo llama como ``uv run run_fly_deploy``. Lee el
    evento, la rama y FLY_DEPLOY_TARGET, elige el toml y el token, y
    corre flyctl.
    """
    config, token_env = fly_deploy_plan()
    token = os.environ.get(token_env, '').strip()
    if not token:
        raise SystemExit(f'Falta el secreto {token_env}.')
    print(f'Desplegando con {config}.')
    environment = os.environ.copy()
    environment[FLY_TOKEN_ENV] = token
    subprocess.run(
        ['flyctl', 'deploy', '--config', config, '--remote-only', '--ha=false'],
        check=True,
        env=environment,
    )
