"""Páginas del hub, charlas de cada evento y el directorio de organizadores.

Acerca, código de conducta, cómo participar y gobernanza usan el mismo cuerpo.
Eventos, organizadores, recursos y legado tienen el suyo. El menú las pide en un orden fijo.
"""

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, QuerySet
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext_lazy as _
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Orderable, Page, TranslatableMixin
from wagtail.search import index
from wagtail.snippets.models import register_snippet

from pyve_web.pyve_site.community import (
    RICH_TEXT_FEATURES,
    CommunityNavigation,
    CommunityStreamBlock,
    ResourceStreamBlock,
    ShownInMenusMixin,
)
from pyve_web.pyve_site.core.privacy import PrivacyLedger, PublicPageMixIn
from pyve_web.pyve_site.legacy_content import LegacyCatalog


class CommunityBodyPageModel(PublicPageMixIn, Page):
    """Página abstracta con el cuerpo compartido de título y párrafo."""

    body = StreamField(
        CommunityStreamBlock(),
        use_json_field=True,
        blank=True,
    )

    content_panels = Page.content_panels + [
        FieldPanel(field_name='body'),
    ]

    search_fields = Page.search_fields + [
        index.SearchField(field_name='body'),
    ]

    class Meta:
        """Esta base no se guarda en la base de datos. Las páginas concretas la extienden."""

        abstract = True


class DraftNoticePageMixin(Page):
    """Muestra un aviso público mientras una página de política sigue en borrador."""

    show_draft_notice = models.BooleanField(
        default=True,
        verbose_name=_('Mostrar aviso de borrador'),
        help_text=_('Muestra en la página pública que el texto todavía es un borrador.'),
    )

    class Meta:
        """El aviso queda abstracto para que cada página de política lo reutilice."""

        abstract = True


class AboutPageModel(ShownInMenusMixin, CommunityBodyPageModel):
    """Quién es PyVE, para qué existe y cómo llegó la comunidad hasta aquí."""

    template = 'pyve_site/community_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count_per_parent = 1

    class Meta:
        """Nombre en el admin de la página Quiénes somos."""

        verbose_name = _('Página Quiénes somos')
        verbose_name_plural = _('Páginas Quiénes somos')


class LegacyPageModel(ShownInMenusMixin, PublicPageMixIn, Page):
    """El archivo del trabajo que la comunidad ya hizo, con el crédito al lado de cada pieza."""

    template = 'pyve_site/legacy_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count_per_parent = 1

    intro = RichTextField(
        blank=True,
        features=RICH_TEXT_FEATURES,
        verbose_name=_('Introducción'),
    )

    content_panels = Page.content_panels + [
        FieldPanel(field_name='intro'),
    ]

    search_fields = Page.search_fields + [
        index.SearchField(field_name='intro'),
    ]

    class Meta:
        """Nombre en el admin de la página Legado."""

        verbose_name = _('Página Legado')
        verbose_name_plural = _('Páginas Legado')

    def catalog(self) -> LegacyCatalog:
        """Devuelve los hechos verificados en el idioma de esta página."""
        language = LegacyCatalog.SPANISH
        if self.locale_id:
            language = self.locale.language_code
        return LegacyCatalog.for_language(language=language)


class CodeOfConductPageModel(ShownInMenusMixin, DraftNoticePageMixin, CommunityBodyPageModel):
    """El trato que se espera, cómo avisar y qué pasa cuando alguien se pasa."""

    template = 'pyve_site/community_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count_per_parent = 1

    content_panels = CommunityBodyPageModel.content_panels + [
        FieldPanel(field_name='show_draft_notice'),
    ]

    class Meta:
        """Nombre en el admin de la página de código de conducta."""

        verbose_name = _('Página Código de conducta')
        verbose_name_plural = _('Páginas Código de conducta')


class ContributePageModel(ShownInMenusMixin, CommunityBodyPageModel):
    """Cómo se suma la gente, propone charlas y eventos, y ayuda con el sitio."""

    template = 'pyve_site/community_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count_per_parent = 1

    class Meta:
        """Nombre en el admin de la página Cómo participar."""

        verbose_name = _('Página Cómo participar')
        verbose_name_plural = _('Páginas Cómo participar')


class GovernancePageModel(DraftNoticePageMixin, CommunityBodyPageModel):
    """Borrador de cómo se organiza la comunidad. Sigue en su URL y no entra al menú."""

    template = 'pyve_site/community_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count_per_parent = 1

    content_panels = CommunityBodyPageModel.content_panels + [
        FieldPanel(field_name='show_draft_notice'),
    ]

    class Meta:
        """Nombre en el admin de la página de gobernanza."""

        verbose_name = _('Página Gobernanza')
        verbose_name_plural = _('Páginas Gobernanza')


class EventTalkModel(Orderable):
    """Una charla opcional, pegada a la página de un evento."""

    event = ParentalKey(
        to='pyve_site.EventPageModel',
        on_delete=models.CASCADE,
        related_name='talks',
    )
    title = models.CharField(max_length=200, verbose_name=_('Título'))
    speaker_name = models.CharField(max_length=200, blank=True, verbose_name=_('Persona'))
    summary = models.TextField(blank=True, verbose_name=_('Resumen'))

    panels = [
        FieldPanel(field_name='title'),
        FieldPanel(field_name='speaker_name'),
        FieldPanel(field_name='summary'),
    ]

    class Meta:
        """Nombre en el admin y el orden de una charla dentro del evento."""

        verbose_name = _('Charla')
        verbose_name_plural = _('Charlas')
        ordering = ['sort_order']

    def __str__(self) -> str:
        """Devuelve el título de la charla y, si lo sabemos, quién la da."""
        if self.speaker_name:
            return f'{self.title} ({self.speaker_name})'
        return self.title


class EventPageModel(PublicPageMixIn, Page):
    """Un evento de la comunidad, con horario, lugar o enlace, y charlas opcionales."""

    DEFAULT_TIMEZONE = 'America/Caracas'

    template = 'pyve_site/event_page.html'
    parent_page_types = ['pyve_site.EventIndexPageModel']
    subpage_types: list[str] = []

    start_at = models.DateTimeField(verbose_name=_('Inicio'), db_index=True)
    end_at = models.DateTimeField(verbose_name=_('Cierre'), db_index=True)
    timezone_name = models.CharField(
        max_length=64,
        default=DEFAULT_TIMEZONE,
        verbose_name=_('Zona horaria'),
        help_text=_('Se usa para mostrar el horario. Caracas es el valor inicial.'),
    )
    location = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_('Lugar'),
        help_text=_('Lugar del evento, si es presencial.'),
    )
    online_url = models.URLField(
        blank=True,
        verbose_name=_('Enlace en línea'),
        help_text=_('Enlace de la reunión, si es en línea. Puedes llenar este campo, el lugar, o los dos.'),
    )
    description = RichTextField(
        blank=True,
        features=RICH_TEXT_FEATURES,
        verbose_name=_('Descripción'),
    )
    registration_url = models.URLField(blank=True, verbose_name=_('Enlace de registro'))

    content_panels = Page.content_panels + [
        FieldPanel(field_name='start_at'),
        FieldPanel(field_name='end_at'),
        FieldPanel(field_name='timezone_name'),
        FieldPanel(field_name='location'),
        FieldPanel(field_name='online_url'),
        FieldPanel(field_name='registration_url'),
        FieldPanel(field_name='description'),
        InlinePanel(relation_name='talks', heading=_('Charlas'), label=_('Charla')),
    ]

    search_fields = Page.search_fields + [
        index.SearchField(field_name='description'),
        index.SearchField(field_name='location'),
        index.FilterField(field_name='start_at'),
    ]

    class Meta:
        """Nombre en el admin y la regla de que el evento cierra después de empezar."""

        verbose_name = _('Evento')
        verbose_name_plural = _('Eventos')
        constraints = [
            models.CheckConstraint(
                condition=Q(end_at__gt=models.F('start_at')),
                name='pyve_event_end_after_start',
            ),
        ]

    def clean(self) -> None:
        """Rechaza una zona horaria que no existe, o un cierre que no es posterior al inicio."""
        super().clean()
        errors: dict[str, list[str]] = {}
        if not self.timezone_is_known():
            errors['timezone_name'] = [_('Esa zona horaria no existe.')]
        if self.start_at and self.end_at and self.end_at <= self.start_at:
            errors['end_at'] = [_('La hora de cierre tiene que ser posterior a la de inicio.')]
        if errors:
            raise ValidationError(errors)

    def timezone_is_known(self) -> bool:
        """Dice si el nombre de la zona está en la base de zonas horarias de la IANA."""
        if not self.timezone_name:
            return False
        try:
            ZoneInfo(key=self.timezone_name)
        except ZoneInfoNotFoundError:
            return False
        return True

    def zone(self) -> ZoneInfo:
        """Devuelve la zona del evento, o Caracas si el nombre guardado no sirve."""
        if self.timezone_is_known():
            return ZoneInfo(key=self.timezone_name)
        return ZoneInfo(key=self.DEFAULT_TIMEZONE)

    def schedule_label(self) -> str:
        """Describe el horario del evento en su propia zona horaria."""
        with timezone.override(timezone=self.zone()):
            start_local = timezone.localtime(value=self.start_at)
            end_local = timezone.localtime(value=self.end_at)
            if start_local.date() == end_local.date():
                day = date_format(value=self.start_at, format='j F Y')
                start_time = date_format(value=self.start_at, format='H:i')
                end_time = date_format(value=self.end_at, format='H:i')
                return f'{day}, {start_time}–{end_time} ({self.timezone_name})'
            start_text = date_format(value=self.start_at, format='j F Y, H:i')
            end_text = date_format(value=self.end_at, format='j F Y, H:i')
            return f'{start_text} – {end_text} ({self.timezone_name})'

    def starts_at_utc(self) -> datetime:
        """Devuelve el instante de inicio en UTC, para el calendario."""
        return self.start_at.astimezone(tz=timezone.UTC)

    def ends_at_utc(self) -> datetime:
        """Devuelve el instante de cierre en UTC, para el calendario."""
        return self.end_at.astimezone(tz=timezone.UTC)


class EventIndexPageModel(ShownInMenusMixin, PublicPageMixIn, Page):
    """Lista los eventos que vienen y los que ya pasaron, y apunta al calendario iCal."""

    template = 'pyve_site/event_index_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types = ['pyve_site.EventPageModel']
    max_count_per_parent = 1

    intro = RichTextField(
        blank=True,
        features=RICH_TEXT_FEATURES,
        verbose_name=_('Introducción'),
    )

    content_panels = Page.content_panels + [
        FieldPanel(field_name='intro'),
    ]

    search_fields = Page.search_fields + [
        index.SearchField(field_name='intro'),
    ]

    class Meta:
        """Nombre en el admin de la página que lista los eventos."""

        verbose_name = _('Página índice de eventos')
        verbose_name_plural = _('Páginas índice de eventos')

    def child_events(self) -> QuerySet[EventPageModel]:
        """Devuelve los eventos públicos y en vivo publicados bajo esta página."""
        return PrivacyLedger.only_public(EventPageModel.objects.child_of(other=self).live())

    def upcoming_events(self) -> QuerySet[EventPageModel]:
        """Devuelve los eventos que no han cerrado, el más próximo primero."""
        return self.child_events().filter(end_at__gte=timezone.now()).order_by('start_at')

    def past_events(self) -> QuerySet[EventPageModel]:
        """Devuelve los eventos que ya cerraron, el más reciente primero."""
        return self.child_events().filter(end_at__lt=timezone.now()).order_by('-start_at')


class OrganizersPageModel(PublicPageMixIn, Page):
    """Directorio de organizadores. Sigue en su URL y no entra al menú."""

    template = 'pyve_site/organizers_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count_per_parent = 1

    intro = RichTextField(
        blank=True,
        features=RICH_TEXT_FEATURES,
        verbose_name=_('Introducción'),
    )

    content_panels = Page.content_panels + [
        FieldPanel(field_name='intro'),
    ]

    search_fields = Page.search_fields + [
        index.SearchField(field_name='intro'),
    ]

    class Meta:
        """Nombre en el admin de la página de organizadores."""

        verbose_name = _('Página de organizadores')
        verbose_name_plural = _('Páginas de organizadores')

    def organizers(self) -> QuerySet[OrganizerModel]:
        """Devuelve los perfiles activos de organizadores en el idioma de esta página."""
        return OrganizerModel.objects.filter(locale=self.locale, active=True).order_by('sort_order', 'name')


class ResourcesPageModel(ShownInMenusMixin, PublicPageMixIn, Page):
    """Enlaces para aprender, agrupados en categorías que el editor puede reordenar."""

    template = 'pyve_site/resources_page.html'
    parent_page_types = ['pyve_site.PyVEHomePageModel']
    subpage_types: list[str] = []
    max_count_per_parent = 1

    intro = RichTextField(
        blank=True,
        features=RICH_TEXT_FEATURES,
        verbose_name=_('Introducción'),
    )
    body = StreamField(
        ResourceStreamBlock(),
        use_json_field=True,
        blank=True,
        verbose_name=_('Categorías'),
    )

    content_panels = Page.content_panels + [
        FieldPanel(field_name='intro'),
        FieldPanel(field_name='body'),
    ]

    search_fields = Page.search_fields + [
        index.SearchField(field_name='intro'),
        index.SearchField(field_name='body'),
    ]

    class Meta:
        """Nombre en el admin de la página de recursos."""

        verbose_name = _('Página de recursos')
        verbose_name_plural = _('Páginas de recursos')


@register_snippet
class OrganizerModel(TranslatableMixin, models.Model):
    """Una persona que ayuda a mover PyVE. Se edita desde los fragmentos de Wagtail."""

    name = models.CharField(max_length=150, verbose_name=_('Nombre'))
    role = models.CharField(max_length=150, blank=True, verbose_name=_('Rol'))
    photo = models.ForeignKey(
        to='wagtailimages.Image',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
        verbose_name=_('Foto'),
    )
    bio = RichTextField(blank=True, features=['bold', 'italic', 'link'], verbose_name=_('Biografía'))
    github_url = models.URLField(blank=True, verbose_name=_('GitHub'))
    x_url = models.URLField(blank=True, verbose_name=_('X'))
    linkedin_url = models.URLField(blank=True, verbose_name=_('LinkedIn'))
    active = models.BooleanField(default=True, verbose_name=_('Activo'))
    sort_order = models.PositiveIntegerField(default=0, verbose_name=_('Orden'))
    # Si no se excluye, la copia de traducción reutiliza la clave primaria de esta fila.
    default_exclude_fields_in_copy = ['id']

    panels = [
        FieldPanel(field_name='name'),
        FieldPanel(field_name='role'),
        FieldPanel(field_name='photo'),
        FieldPanel(field_name='bio'),
        FieldPanel(field_name='github_url'),
        FieldPanel(field_name='x_url'),
        FieldPanel(field_name='linkedin_url'),
        FieldPanel(field_name='active'),
        FieldPanel(field_name='sort_order'),
    ]

    class Meta:
        """Un perfil por idioma, ordenado para el directorio público."""

        verbose_name = _('Organizador')
        verbose_name_plural = _('Organizadores')
        ordering = ['sort_order', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['translation_key', 'locale'],
                name='unique_translation_key_locale_pyve_site_organizermodel',
            ),
        ]

    def __str__(self) -> str:
        """Devuelve el nombre y el rol tal como se ven en el admin."""
        if self.role:
            return f'{self.name} ({self.role})'
        return self.name


# Páginas del hub en el orden en que el código las conoce.
# Gobernanza y organizadores no están: siguen publicadas, fuera del menú.
CommunityNavigation.PAGE_MODELS = (
    AboutPageModel,
    LegacyPageModel,
    CodeOfConductPageModel,
    ContributePageModel,
    EventIndexPageModel,
    ResourcesPageModel,
)
