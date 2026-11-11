import os
import subprocess


def _run_wsgi_server(bind):
    CPU_COUNT = os.process_cpu_count() or os.cpu_count() or 1
    subprocess.run(
        [
            'gunicorn',
            '--bind',
            bind,
            '--workers',
            str(CPU_COUNT),
            '--worker-class',
            'gthread',
            '--threads',
            '4',
            'pyve_web.wsgi:application',
        ],
        check=True,
    )


def run_wsgi_server():
    _run_wsgi_server(bind='127.0.0.1:8054')


def run_wsgi_server_docker():
    _run_wsgi_server(bind='0.0.0.0:8054')
