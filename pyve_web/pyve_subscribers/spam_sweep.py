"""Busca suscriptores que parecen spam, para marcarlos o borrarlos.

No guarda la IP de los altas nuevas. Si alguna ficha ya trae una IP en
data, o en un campo del modelo, se usa para ver ráfagas. Si no, esa
señal se omite y el reporte lo dice. No se agrega una migración.
"""

from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from pyve_web.pyve_subscribers.disposable_emails import DisposableEmailChecker
from pyve_web.pyve_subscribers.models import PyVESubscriberModel

STALE_UNCONFIRMED_DAYS = 14
SIGNUP_SPAM_IP_BURST = 8
SPAM_FLAG_KEY = 'spam_flag'
SPAM_REASONS_KEY = 'spam_reasons'
REASON_DISPOSABLE = 'correo desechable'
REASON_JUNK_NAME = 'nombre con enlace o basura'
REASON_IP_BURST = 'muchos registros desde la misma IP'
IP_FIELD_NAMES: tuple[str, ...] = ('client_ip', 'ip_address', 'remote_addr')
IP_DATA_KEYS: tuple[str, ...] = ('client_ip', 'ip', 'ip_address', 'remote_addr')
JUNK_NAME_SNIPPETS: tuple[str, ...] = (
    'http://',
    'https://',
    'www.',
    '<script',
    '<a ',
    '<a>',
    'href=',
    'bit.ly/',
    'viagra',
    'cialis',
    'casino',
)
IP_SIGNAL_SKIPPED = 'No se revisaron ráfagas por IP: la ficha no guarda la dirección del cliente.'


class SpamHit:
    """Un suscriptor que coincide con al menos una señal, y la lista de porqués."""

    def __init__(self, subscriber: PyVESubscriberModel, reasons: list[str]) -> None:
        """Guarda la ficha y las razones, en el orden en que se encontraron."""
        self.subscriber = subscriber
        self.reasons = reasons


class SpamSweepReport:
    """El texto del barrido y las fichas que coincidieron."""

    def __init__(self, reviewed: int, hits: list[SpamHit], ip_signal_used: bool) -> None:
        """Arma el reporte a partir de lo que el barrido ya revisó."""
        self.reviewed = reviewed
        self.hits = hits
        self.ip_signal_used = ip_signal_used

    def lines(self) -> list[str]:
        """Líneas listas para imprimir. No cambia la base."""
        output = [
            f'Suscriptores revisados: {self.reviewed}',
            f'Coincidencias: {len(self.hits)}',
        ]
        if not self.ip_signal_used:
            output.append(IP_SIGNAL_SKIPPED)
        if not self.hits:
            output.append('Nada que reportar.')
            return output
        for hit in self.hits:
            output.append(f'- {hit.subscriber.email}')
            for reason in hit.reasons:
                output.append(f'  {reason}')
        return output


class JunkNameDetector:
    """Reconoce nombres que son un enlace, HTML o un reclamo obvio."""

    def looks_like_junk(self, first_name: str | None, last_name: str | None) -> bool:
        """Verdadero si el nombre o el apellido traen una de las marcas de basura."""
        return self.text_is_junk(first_name or '') or self.text_is_junk(last_name or '')

    def text_is_junk(self, value: str) -> bool:
        """Busca las marcas en minúsculas. Un nombre vacío no es basura."""
        text = value.strip().lower()
        if text == '':
            return False
        return any(snippet in text for snippet in JUNK_NAME_SNIPPETS)


class SpamFlagStore:
    """Marca la ficha dentro del JSON data, que ya existe.

    active sigue significando si la persona quiere estar en la lista.
    No se usa para el spam y no se crea una columna nueva.
    """

    def can_flag(self) -> bool:
        """Verdadero si el modelo ya tiene el JSON data donde cabe la marca."""
        return any(field.name == 'data' for field in PyVESubscriberModel._meta.fields)

    def payload_of(self, subscriber: PyVESubscriberModel) -> dict[str, object]:
        """Copia el JSON de la ficha. Si no es un objeto, empieza de cero."""
        raw = subscriber.data
        if isinstance(raw, dict):
            return dict(raw)
        return {}

    def mark(self, hit: SpamHit) -> None:
        """Escribe spam_flag y las razones, y guarda solo data y updated."""
        payload = self.payload_of(hit.subscriber)
        payload[SPAM_FLAG_KEY] = True
        payload[SPAM_REASONS_KEY] = list(hit.reasons)
        hit.subscriber.data = payload
        hit.subscriber.save(update_fields=['data', 'updated'])


class SpamSubscriberSweep:
    """Reúne las fichas que parecen spam. Por su cuenta no borra ni marca."""

    def __init__(self, older_than_days: int = STALE_UNCONFIRMED_DAYS) -> None:
        """Fija a partir de cuántos días un alta sin confirmar entra en el reporte."""
        self.older_than_days = older_than_days
        self.email_checker = DisposableEmailChecker()
        self.junk_names = JunkNameDetector()
        self.flag_store = SpamFlagStore()

    def model_ip_field(self) -> str:
        """Nombre del campo de IP si el modelo ya tiene uno. Si no, cadena vacía."""
        names = {field.name for field in PyVESubscriberModel._meta.fields}
        for candidate in IP_FIELD_NAMES:
            if candidate in names:
                return candidate
        return ''

    def stored_ip(self, subscriber: PyVESubscriberModel) -> str:
        """IP guardada en un campo del modelo o en data. Vacío si no hay ninguna."""
        field_name = self.model_ip_field()
        if field_name:
            raw_field = getattr(subscriber, field_name)
            if isinstance(raw_field, str) and raw_field.strip():
                return raw_field.strip()
        raw = subscriber.data
        if not isinstance(raw, dict):
            return ''
        for key in IP_DATA_KEYS:
            value = raw.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ''

    def ip_counts(self, subscribers: list[PyVESubscriberModel]) -> dict[str, int]:
        """Cuántas fichas comparten cada IP guardada. Las que no tienen IP no entran."""
        counts: dict[str, int] = {}
        for subscriber in subscribers:
            ip = self.stored_ip(subscriber)
            if ip == '':
                continue
            counts[ip] = counts.get(ip, 0) + 1
        return counts

    def stale_reason(self) -> str:
        """Texto de la señal de doble opt-in que nunca se confirmó."""
        return f'sin confirmar desde hace al menos {self.older_than_days} días'

    def is_stale_unconfirmed(self, subscriber: PyVESubscriberModel) -> bool:
        """Verdadero si nunca confirmó y el alta ya tiene los días pedidos."""
        if subscriber.verified or subscriber.created is None:
            return False
        cutoff = timezone.now() - timedelta(days=self.older_than_days)
        return subscriber.created <= cutoff

    def reasons_for(self, subscriber: PyVESubscriberModel, ip_counts: dict[str, int]) -> list[str]:
        """Señales que aplican a esta ficha, en un orden estable."""
        reasons: list[str] = []
        if self.email_checker.is_disposable(subscriber.email):
            reasons.append(REASON_DISPOSABLE)
        if self.is_stale_unconfirmed(subscriber):
            reasons.append(self.stale_reason())
        if self.junk_names.looks_like_junk(subscriber.first_name, subscriber.last_name):
            reasons.append(REASON_JUNK_NAME)
        ip = self.stored_ip(subscriber)
        if ip and ip_counts.get(ip, 0) >= SIGNUP_SPAM_IP_BURST:
            reasons.append(REASON_IP_BURST)
        return reasons

    def collect(self) -> SpamSweepReport:
        """Lee las fichas y arma el reporte. No escribe."""
        subscribers = list(PyVESubscriberModel.objects.all().order_by('email'))
        counts = self.ip_counts(subscribers)
        ip_signal_used = self.model_ip_field() != '' or bool(counts)
        hits: list[SpamHit] = []
        for subscriber in subscribers:
            reasons = self.reasons_for(subscriber, counts)
            if reasons:
                hits.append(SpamHit(subscriber=subscriber, reasons=reasons))
        return SpamSweepReport(reviewed=len(subscribers), hits=hits, ip_signal_used=ip_signal_used)

    def flag(self, hits: list[SpamHit]) -> int:
        """Marca cada coincidencia. Devuelve cuántas se marcaron.

        Si el modelo no tiene dónde guardar la marca, no toca nada y devuelve cero.
        Quien llame debe mirar can_flag antes, para poder decirlo en el reporte.
        """
        if not self.flag_store.can_flag():
            return 0
        for hit in hits:
            self.flag_store.mark(hit)
        return len(hits)

    def purge(self, hits: list[SpamHit]) -> int:
        """Borra solo las fichas del reporte y devuelve cuántas eran."""
        identifiers = [hit.subscriber.pk for hit in hits]
        queryset = PyVESubscriberModel.objects.filter(pk__in=identifiers)
        count = queryset.count()
        queryset.delete()
        return count
