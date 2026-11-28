from django.apps import AppConfig


class PyVEHomeConfig(AppConfig):
    """La app del sitio público. Al arrancar deja listo el recuerdo de idiomas y de páginas privadas."""

    name = 'pyve_web.pyve_site'

    def ready(self) -> None:
        """Conecta el estante de idiomas y olvida el dato de privacidad si cambia una restricción."""
        from django.db.models.signals import post_delete, post_save
        from wagtail.models import PageViewRestriction

        from pyve_web.pyve_site.core.locales import LocaleShelf
        from pyve_web.pyve_site.core.privacy import PrivacyLedger

        LocaleShelf.install()
        post_save.connect(
            PrivacyLedger.forget,
            sender=PageViewRestriction,
            dispatch_uid='pyve_privacy_save',
        )
        post_delete.connect(
            PrivacyLedger.forget,
            sender=PageViewRestriction,
            dispatch_uid='pyve_privacy_delete',
        )
