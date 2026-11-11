import os
import subprocess


def run_wsgi_server():
    CPU_COUNT = os.process_cpu_count() or os.cpu_count() or 1
    THREADS = CPU_COUNT * 2 + 1
    subprocess.run(
        [
            'granian',
            '--host',
            '0.0.0.0',
            '--port',
            '8054',
            '--backpressure',
            str(THREADS),
            '--interface',
            'wsgi',
            '--workers',
            str(CPU_COUNT),
            '--blocking-threads',
            '4',
            'pyve_web.wsgi:application',
        ],
        check=True,
    )
