"""Arranca Gunicorn o Granian, en la máquina o dentro del contenedor.

El contenedor arranca Granian. El puerto, los procesos y los hilos salen
del entorno, para que Fly.io los cambie sin reconstruir la imagen. Las
migraciones y collectstatic se quedan en el comando de release: al
construir la imagen no están las credenciales de DigitalOcean Spaces.
"""

import argparse
import os
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Sequence

DEFAULT_BIND_HOST = '127.0.0.1'
DOCKER_BIND_HOST = '0.0.0.0'
DEFAULT_PORT = 8000
DEFAULT_THREAD_COUNT = 2
MAX_WORKER_COUNT = 2
HEALTHCHECK_TIMEOUT_SECONDS = 4
WSGI_APPLICATION = 'pyve_web.wsgi:application'
PORT_ENV = 'PORT'
WORKERS_ENV = 'WEB_WORKERS'
THREADS_ENV = 'WEB_THREADS'
# La misma ruta que sirve pyve_web.health.HealthcheckView.
HEALTHCHECK_PATH = '/healthz/'


class ProcessLimitMixin:
    """Procesos, hilos y puerto que comparten Gunicorn y Granian."""

    def worker_count(self) -> int:
        """Un proceso por CPU, y nunca más de dos."""
        cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)
        available = cpu_count() or os.cpu_count() or 1
        return min(MAX_WORKER_COUNT, available)

    def positive_from_env(self, name: str) -> int | None:
        """Lee un entero positivo del entorno, o None si no está definido."""
        raw = os.environ.get(name, '').strip()
        if not raw:
            return None
        value = int(raw)
        if value < 1:
            raise ValueError(f'{name} must be at least 1')
        return value

    def configured_workers(self) -> int:
        """Prefiere WEB_WORKERS cuando está definido; si no, sigue el tope de CPU."""
        raw = self.positive_from_env(name=WORKERS_ENV)
        if raw is None:
            return self.worker_count()
        return raw

    def configured_threads(self) -> int:
        """Prefiere WEB_THREADS cuando está definido; si no, dos hilos por proceso."""
        raw = self.positive_from_env(name=THREADS_ENV)
        if raw is None:
            return DEFAULT_THREAD_COUNT
        return raw

    def configured_port(self) -> int:
        """Lee PORT. Fly y la sonda del contenedor usan ese mismo valor."""
        raw = os.environ.get(PORT_ENV, '').strip()
        if not raw:
            return DEFAULT_PORT
        port = int(raw)
        if not 1 <= port <= 65535:
            raise ValueError('PORT must be between 1 and 65535')
        return port


class ServerProcess(ProcessLimitMixin):
    """Un proceso WSGI atado a un host y un puerto."""

    def __init__(self, host: str, port: int, workers: int | None, threads: int) -> None:
        """Guarda la dirección. Si no hay número de procesos, usa WEB_WORKERS o el tope de CPU."""
        self.host = host
        self.port = port
        self.workers = self.configured_workers() if workers is None else workers
        self.threads = threads

    def command(self) -> list[str]:
        """Argumentos que arrancan este servidor. Cada subclase los completa."""
        raise NotImplementedError

    def run(self) -> None:
        """Arranca el servidor y falla si el proceso sale con error."""
        subprocess.run(self.command(), check=True)


class GunicornServer(ServerProcess):
    """Gunicorn con el worker gthread, para el comando que no usa Docker."""

    def bracket_ipv6(self, host: str) -> str:
        """Gunicorn quiere una dirección IPv6 escrita como [::1]."""
        if ':' in host and not host.startswith('['):
            return f'[{host}]'
        return host

    def command(self) -> list[str]:
        """Argumentos de Gunicorn sirviendo la aplicación WSGI de Wagtail."""
        return [
            'gunicorn',
            '--bind',
            f'{self.bracket_ipv6(host=self.host)}:{self.port}',
            '--workers',
            str(self.workers),
            '--worker-class',
            'gthread',
            '--threads',
            str(self.threads),
            WSGI_APPLICATION,
        ]


class GranianServer(ServerProcess):
    """Granian en modo WSGI. Es el servidor que corre el contenedor."""

    def command(self) -> list[str]:
        """Argumentos de Granian. Los hilos de aquí son los hilos bloqueantes de WSGI."""
        return [
            'granian',
            '--host',
            self.host,
            '--port',
            str(self.port),
            '--interface',
            'wsgi',
            '--workers',
            str(self.workers),
            '--blocking-threads',
            str(self.threads),
            WSGI_APPLICATION,
        ]


class ServerCli(ProcessLimitMixin):
    """Lee --host, --port, --workers y --threads, y arranca un servidor."""

    def __init__(self, server: type[ServerProcess], default_host: str) -> None:
        """Recuerda qué clase de servidor arrancar y qué host usar por defecto."""
        self.server = server
        self.default_host = default_host

    def build_parser(self) -> argparse.ArgumentParser:
        """Arma el parser. Si el entorno define un valor, ese es el de por defecto."""
        parser = argparse.ArgumentParser()
        parser.add_argument('--host', default=self.default_host)
        parser.add_argument('--port', type=int, default=self.configured_port())
        parser.add_argument('--workers', type=int, default=None)
        parser.add_argument('--threads', type=int, default=self.configured_threads())
        return parser

    def validate(self, parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
        """Rechaza un puerto, un número de procesos o de hilos que no se pueda usar."""
        if not 1 <= args.port <= 65535:
            parser.error('port must be between 1 and 65535')
        if args.workers is not None and args.workers < 1:
            parser.error('workers must be at least 1')
        if args.threads < 1:
            parser.error('threads must be at least 1')

    def run(self) -> None:
        """Lee la línea de comandos y arranca el servidor elegido."""
        parser = self.build_parser()
        args = parser.parse_args()
        self.validate(parser=parser, args=args)
        server = self.server(host=args.host, port=args.port, workers=args.workers, threads=args.threads)
        server.run()


class ReleaseStep:
    """Aplica las migraciones y sube los estáticos una vez por deploy.

    Las credenciales de DigitalOcean Spaces no están cuando se construye
    la imagen. Fly corre este comando en una máquina temporal que ya
    tiene esos secretos, y solo después arranca los servidores.
    """

    def manage(self, arguments: Sequence[str]) -> None:
        """Corre un comando de manage.py en el directorio de la aplicación."""
        subprocess.run(['python', 'manage.py', *arguments], check=True)

    def run(self) -> None:
        """Primero migra, y después publica los estáticos en el almacenamiento configurado."""
        self.manage(arguments=['migrate', '--noinput'])
        self.manage(arguments=['collectstatic', '--noinput'])


class ContainerHealthcheck:
    """Pide la ruta local de salud y convierte la respuesta en un código de salida."""

    def __init__(self, port: int | None = None, timeout_seconds: float = HEALTHCHECK_TIMEOUT_SECONDS) -> None:
        """Usa PORT del entorno, salvo que quien llama pase un puerto."""
        limits = ProcessLimitMixin()
        self.port = limits.configured_port() if port is None else port
        self.timeout_seconds = timeout_seconds

    def url(self) -> str:
        """Dirección donde Granian escucha dentro de este contenedor."""
        return f'http://127.0.0.1:{self.port}{HEALTHCHECK_PATH}'

    def run(self) -> int:
        """Devuelve 0 si /healthz/ responde 200, y 1 en cualquier otro caso."""
        request = urllib.request.Request(url=self.url(), method='GET')
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                if response.status != 200:
                    return 1
        except (urllib.error.URLError, TimeoutError, OSError):
            return 1
        return 0


def cli_run_wsgi_server() -> None:
    """Arranca Gunicorn en la máquina local."""
    ServerCli(server=GunicornServer, default_host=DEFAULT_BIND_HOST).run()


def cli_run_wsgi_server_docker() -> None:
    """Arranca Gunicorn en todas las interfaces."""
    ServerCli(server=GunicornServer, default_host=DOCKER_BIND_HOST).run()


def cli_run_granian_wsgi_server() -> None:
    """Arranca Granian en la máquina local."""
    ServerCli(server=GranianServer, default_host=DEFAULT_BIND_HOST).run()


def cli_run_granian_wsgi_server_docker() -> None:
    """Arranca Granian en todas las interfaces. Es el comando del contenedor."""
    ServerCli(server=GranianServer, default_host=DOCKER_BIND_HOST).run()


def cli_run_release() -> None:
    """Migra y recoge los estáticos. Fly llama esto antes de servir tráfico."""
    ReleaseStep().run()


def cli_run_healthcheck() -> None:
    """Sale en 0 si la ruta local de salud responde. El HEALTHCHECK de la imagen usa esto."""
    status = ContainerHealthcheck().run()
    sys.exit(status)
