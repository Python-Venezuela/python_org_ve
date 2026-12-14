"""Comando para revisar, marcar o borrar suscriptores que parecen spam.

Por defecto solo imprime el reporte. --flag escribe la marca en data
si ese campo existe. --purge borra, y pide --yes o una confirmación
escrita. No está pensado para correr solo contra la base de producción.
"""

from __future__ import annotations

import sys
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from pyve_web.pyve_subscribers.spam_sweep import STALE_UNCONFIRMED_DAYS, SpamFlagStore, SpamSubscriberSweep

CONFIRMATION_WORDS = frozenset({'si', 'sí', 'yes'})


class Command(BaseCommand):
    """Imprime el barrido y, si se pide, marca o borra lo que coincidió."""

    help = (
        'Revisa suscriptores que parecen spam. Sin --flag ni --purge solo imprime. '
        '--purge borra y exige --yes o escribir si.'
    )
    stealth_options = ('stdin',)

    def add_arguments(self, parser: Any) -> None:
        """Define la simulación, la marca, el borrado y los días sin confirmar."""
        parser.add_argument(
            '--flag',
            action='store_true',
            help='Marca las coincidencias en data, si el modelo ya tiene ese campo.',
        )
        parser.add_argument(
            '--purge',
            action='store_true',
            help='Borra las coincidencias. Pide --yes o una confirmación.',
        )
        parser.add_argument(
            '--yes',
            action='store_true',
            help='Confirma el borrado sin preguntar.',
        )
        parser.add_argument(
            '--older-than-days',
            type=int,
            default=STALE_UNCONFIRMED_DAYS,
            help='Días sin confirmar el correo para tratar el alta como vieja. Por defecto, 14.',
        )

    def handle(self, *args: object, **options: Any) -> None:
        """Imprime el reporte y aplica marca o borrado solo si se pidió."""
        if options['flag'] and options['purge']:
            raise CommandError('Elige marcar o borrar, no las dos cosas a la vez.')
        older_than_days = options['older_than_days']
        if not isinstance(older_than_days, int) or older_than_days < 1:
            raise CommandError('Los días tienen que ser un entero mayor que cero.')

        sweep = SpamSubscriberSweep(older_than_days=older_than_days)
        report = sweep.collect()
        for line in report.lines():
            self.stdout.write(line)

        if not options['flag'] and not options['purge']:
            self.stdout.write('Simulación. No se cambió nada.')
            return

        if not report.hits:
            if options['flag']:
                self.stdout.write('No hay nada que marcar.')
            else:
                self.stdout.write('No hay nada que borrar.')
            return

        if options['flag']:
            self.flag_hits(sweep=sweep, count=len(report.hits), hits=report.hits)
            return

        if not options['yes'] and not self.confirmed_purge(options):
            self.stdout.write('No se borró nada.')
            return
        deleted = sweep.purge(report.hits)
        self.stdout.write(f'Borrados: {deleted}.')

    def flag_hits(self, sweep: SpamSubscriberSweep, count: int, hits: list[Any]) -> None:
        """Marca si hay campo, y si no lo hay lo dice sin inventar una migración."""
        if not SpamFlagStore().can_flag():
            self.stdout.write(
                'No hay un campo donde marcar el spam, y no voy a crear una migración solo para eso. '
                'No se cambió nada.'
            )
            return
        marked = sweep.flag(hits)
        self.stdout.write(f'Marcados: {marked}. La marca quedó en data, en spam_flag.')
        if marked != count:
            self.stdout.write(f'Se pidieron {count} y se marcaron {marked}.')

    def confirmed_purge(self, options: dict[str, Any]) -> bool:
        """Lee un sí desde la terminal, o desde el stdin que pasen las pruebas."""
        self.stdout.write('Esto borra los suscriptores del reporte. Escribe si para seguir: ')
        stream = options.get('stdin')
        if stream is None:
            stream = sys.stdin
        readline = getattr(stream, 'readline', None)
        if readline is None:
            return False
        answer = readline()
        if not isinstance(answer, str):
            return False
        return answer.strip().lower() in CONFIRMATION_WORDS
