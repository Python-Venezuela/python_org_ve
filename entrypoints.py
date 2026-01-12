import logging
import os
import subprocess

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def run_wsgi_server():
    CPU_COUNT = os.cpu_count()
    # THREADS = CPU_COUNT * 2 + 1 if not LOCAL else 4
    THREADS = CPU_COUNT * 2 + 1
    subprocess.run(
        [
            'granian',
            '--host',
            '192.2.0.201',
            '--port',
            '8000',
            '--backpressure',
            f'{THREADS}',
            '--interface',
            'wsgi',
            '--workers',
            f'{CPU_COUNT}',
            'pyve_web.wsgi:application',
        ]
    )
