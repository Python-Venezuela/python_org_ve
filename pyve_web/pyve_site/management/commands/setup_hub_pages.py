"""Crea las páginas del hub de PyVE, los eventos de muestra y el perfil de organizador."""

from django.core.management.base import BaseCommand

from pyve_web.pyve_site.hub_setup import HubPageSetup


class Command(BaseCommand):
    """Publica el hub de la comunidad en español e inglés, sin pisar lo ya editado."""

    help = (
        'Crea las páginas del hub de PyVE en español e inglés, dos eventos históricos '
        'y el perfil de Miguel Sanda. No pisa contenido que ya exista.'
    )

    def handle(self, *args: object, **options: object) -> None:
        """Corre el alta e imprime lo que se creó o lo que se dejó como estaba."""
        for line in HubPageSetup().run():
            self.stdout.write(line)
        self.stdout.write(self.style.SUCCESS('Listo.'))
