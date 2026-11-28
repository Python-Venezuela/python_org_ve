"""Arranca Gunicorn o Granian, en la máquina o dentro del contenedor."""

import argparse
import os
import subprocess


def worker_count():
    available_cpus = os.process_cpu_count() or os.cpu_count() or 1
    return min(2, available_cpus)


def run_wsgi_server(host='127.0.0.1', port=8000, workers=None, threads=2):
    if workers is None:
        workers = worker_count()
    if ':' in host and not host.startswith('['):
        host = f'[{host}]'
    subprocess.run(
        [
            'gunicorn',
            '--bind',
            f'{host}:{port}',
            '--workers',
            str(workers),
            '--worker-class',
            'gthread',
            '--threads',
            str(threads),
            'pyve_web.wsgi:application',
        ],
        check=True,
    )


def run_wsgi_server_docker(host='0.0.0.0', port=8000, workers=None, threads=2):
    run_wsgi_server(host=host, port=port, workers=workers, threads=threads)


def run_granian_wsgi_server(host='127.0.0.1', port=8000, workers=None, threads=2):
    if workers is None:
        workers = worker_count()
    subprocess.run(
        [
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
            'pyve_web.wsgi:application',
        ],
        check=True,
    )


def run_granian_wsgi_server_docker(host='0.0.0.0', port=8000, workers=None, threads=2):
    run_granian_wsgi_server(host=host, port=port, workers=workers, threads=threads)


def run_cli(launcher, host):
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default=host)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--workers', type=int, default=None)
    parser.add_argument('--threads', type=int, default=2)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('port must be between 1 and 65535')
    if args.workers is not None and args.workers < 1:
        parser.error('workers must be at least 1')
    if args.threads < 1:
        parser.error('threads must be at least 1')
    launcher(host=args.host, port=args.port, workers=args.workers, threads=args.threads)


def cli_run_wsgi_server():
    run_cli(launcher=run_wsgi_server, host='127.0.0.1')


def cli_run_wsgi_server_docker():
    run_cli(launcher=run_wsgi_server_docker, host='0.0.0.0')


def cli_run_granian_wsgi_server():
    run_cli(launcher=run_granian_wsgi_server, host='127.0.0.1')


def cli_run_granian_wsgi_server_docker():
    run_cli(launcher=run_granian_wsgi_server_docker, host='0.0.0.0')
