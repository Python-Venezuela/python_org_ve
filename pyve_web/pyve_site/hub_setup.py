"""Crea el hub de la comunidad sin pisar páginas que alguien ya editó."""

from django.core.management.base import CommandError
from django.db import transaction
from wagtail.models import Locale, Page, Site

from pyve_web.pyve_site.community import EventIndexPageModel, EventPageModel, OrganizerModel
from pyve_web.pyve_site.hub_content import HubContent, HubEventSpec, HubPageSpec
from pyve_web.pyve_site.models import PyVEHomePageModel


class HubPageSetup:
    """Publica el hub en español e inglés, y después la historia de muestra y el perfil."""

    def __init__(self) -> None:
        """Arranca con la lista de notas vacía, para que el comando la imprima."""
        self.notes: list[str] = []

    def run(self) -> list[str]:
        """Crea lo que falte y deja quieto el contenido que ya existe."""
        with transaction.atomic():
            spanish_home = self.spanish_home()
            english_home = self.ensure_english_home(spanish_home=spanish_home)
            for spec in HubContent.pages():
                self.ensure_page(spec=spec, spanish_home=spanish_home, english_home=english_home)
            self.ensure_events(spanish_home=spanish_home)
            self.ensure_profile(english_locale=english_home.locale)
        return self.notes

    def note(self, message: str) -> None:
        """Guarda una línea de avance para la salida del comando."""
        self.notes.append(message)

    def spanish_home(self) -> PyVEHomePageModel:
        """Busca la portada en español. Si el sitio por defecto la tiene, usa esa."""
        site = Site.objects.filter(is_default_site=True).first()
        if site is not None:
            root = site.root_page.specific
            if isinstance(root, PyVEHomePageModel) and root.locale.language_code == HubContent.SPANISH:
                return root
        home = PyVEHomePageModel.objects.filter(locale__language_code=HubContent.SPANISH).order_by('path').first()
        if home is None:
            raise CommandError(
                'No hay una página de inicio en español. Créala en Wagtail antes de correr este comando.'
            )
        return home

    def ensure_english_home(self, spanish_home: PyVEHomePageModel) -> PyVEHomePageModel:
        """Devuelve la portada en inglés. Crea el idioma y la traducción si todavía no están."""
        english_locale = self.locale(language=HubContent.ENGLISH)
        existing = spanish_home.get_translation_or_none(locale=english_locale)
        if existing is not None:
            self.note(message='La portada en inglés ya existe.')
            return existing.specific
        translated = spanish_home.copy_for_translation(locale=english_locale).specific
        translated.title = 'Python Venezuela'
        self.publish(page=translated)
        self.note(message='Se creó la portada en inglés.')
        return translated

    def locale(self, language: str) -> Locale:
        """Devuelve el locale de Wagtail para un código de idioma y lo crea si todavía no existe."""
        locale, created = Locale.objects.get_or_create(language_code=language)
        if created:
            self.note(message=f'Se creó el idioma {language}.')
        return locale

    def ensure_page(self, spec: HubPageSpec, spanish_home: PyVEHomePageModel, english_home: PyVEHomePageModel) -> None:
        """Crea una página del hub y su traducción al inglés cuando falta alguno de los dos lados."""
        spanish = spec.model.objects.child_of(other=spanish_home).first()
        if spanish is None:
            spanish = self.create_page(parent=spanish_home, spec=spec, language=HubContent.SPANISH)
            self.note(message=f'Se creó la página en español /{spec.spanish_slug}/.')
        else:
            self.note(message=f'La página en español /{spec.spanish_slug}/ ya existe.')
        if spanish.has_translation(locale=english_home.locale):
            self.note(message=f'La página en inglés /{spec.english_slug}/ ya existe.')
            return
        self.translate_page(source=spanish, spec=spec, locale=english_home.locale)
        self.note(message=f'Se creó la página en inglés /{spec.english_slug}/.')

    def create_page(self, parent: Page, spec: HubPageSpec, language: str) -> Page:
        """Agrega una página hija bajo el padre y la publica."""
        page = spec.model(live=False)
        spec.apply(page=page, language=language)
        parent.add_child(instance=page)
        self.publish(page=page)
        return page

    def translate_page(self, source: Page, spec: HubPageSpec, locale: Locale) -> Page:
        """Copia una página en español al inglés y reemplaza el texto copiado."""
        translated = source.copy_for_translation(locale=locale).specific
        spec.apply(page=translated, language=HubContent.ENGLISH)
        self.publish(page=translated)
        return translated

    def ensure_events(self, spanish_home: PyVEHomePageModel) -> None:
        """Publica los eventos históricos bajo el índice en español y los espeja en inglés."""
        index = self.event_index(home=spanish_home, language=HubContent.SPANISH)
        if index is None:
            self.note(message='No se crearon eventos porque falta la página de eventos en español.')
            return
        english_index = index.get_translation_or_none(locale=self.locale(language=HubContent.ENGLISH))
        for spec in HubContent.events():
            self.ensure_event(spec=spec, spanish_index=index, english_index=english_index)

    def event_index(self, home: PyVEHomePageModel, language: str) -> Page | None:
        """Devuelve el índice de eventos que cuelga de esta portada."""
        if language != home.locale.language_code:
            return None
        return EventIndexPageModel.objects.child_of(other=home).first()

    def ensure_event(self, spec: HubEventSpec, spanish_index: Page, english_index: Page | None) -> None:
        """Crea un evento histórico cuando su slug todavía no está bajo el índice."""
        spanish = EventPageModel.objects.child_of(other=spanish_index).filter(slug=spec.slug).first()
        if spanish is None:
            spanish = EventPageModel(
                live=False,
                title=spec.title(language=HubContent.SPANISH),
                slug=spec.slug,
                search_description=spec.summary(language=HubContent.SPANISH),
                start_at=spec.start_at,
                end_at=spec.end_at,
                timezone_name=EventPageModel.DEFAULT_TIMEZONE,
                location=spec.location(language=HubContent.SPANISH),
                description=spec.description_html(language=HubContent.SPANISH),
            )
            spanish_index.add_child(instance=spanish)
            self.publish(page=spanish)
            self.note(message=f'Se creó el evento {spec.slug}.')
        else:
            self.note(message=f'El evento {spec.slug} ya existe.')
        if english_index is None:
            return
        if spanish.has_translation(locale=english_index.locale):
            self.note(message=f'El evento {spec.slug} ya tiene traducción al inglés.')
            return
        translated = spanish.copy_for_translation(locale=english_index.locale).specific
        translated.title = spec.title(language=HubContent.ENGLISH)
        translated.slug = spec.slug
        translated.search_description = spec.summary(language=HubContent.ENGLISH)
        translated.location = spec.location(language=HubContent.ENGLISH)
        translated.description = spec.description_html(language=HubContent.ENGLISH)
        self.publish(page=translated)
        self.note(message=f'Se creó la traducción al inglés de {spec.slug}.')

    def ensure_profile(self, english_locale: Locale) -> None:
        """Crea el perfil de Miguel Sanda en español e inglés cuando falta."""
        spec = HubContent.profile()
        spanish_locale = self.locale(language=HubContent.SPANISH)
        person = OrganizerModel.objects.filter(name=spec.name, locale=spanish_locale).first()
        if person is None:
            person = OrganizerModel(
                name=spec.name,
                role=spec.role(language=HubContent.SPANISH),
                bio=spec.bio(language=HubContent.SPANISH),
                active=True,
                sort_order=0,
                locale=spanish_locale,
            )
            person.save()
            self.note(message='Se creó el perfil de Miguel Sanda.')
        else:
            self.note(message='El perfil de Miguel Sanda ya existe.')
        if person.get_translation_or_none(locale=english_locale) is not None:
            self.note(message='El perfil de Miguel Sanda ya tiene traducción al inglés.')
            return
        translated = person.copy_for_translation(locale=english_locale)
        translated.role = spec.role(language=HubContent.ENGLISH)
        translated.bio = spec.bio(language=HubContent.ENGLISH)
        translated.save()
        self.note(message='Se creó la traducción al inglés del perfil de Miguel Sanda.')

    def publish(self, page: Page) -> None:
        """Guarda la página y deja pública la revisión actual."""
        page.save()
        revision = page.save_revision()
        revision.publish()
