"""Dominios de correo temporal que no acepta la lista.

La lista es una constante que mantenemos a mano. No hay una dependencia
nueva que la baje de internet. Se compara el dominio exacto y cualquier
subdominio, sin importar mayúsculas.
"""

from __future__ import annotations

MAILINATOR_DOMAINS: tuple[str, ...] = (
    'mailinator.com',
    'mailinator.net',
    'mailinator.org',
    'mailinator2.com',
    'mailinater.com',
)

TEMPMAIL_DOMAINS: tuple[str, ...] = (
    'tempmail.com',
    'tempmail.net',
    'tempmail.org',
    'tempmail.io',
    'temp-mail.org',
    'temp-mail.io',
    'tempmailo.com',
    'tempmailaddress.com',
    'tempinbox.com',
    'tempail.com',
    'tempr.email',
    'tmpmail.org',
    'tmpmail.net',
    'tmpeml.com',
    '1secmail.com',
    '1secmail.org',
    '1secmail.net',
    'tempomail.fr',
)

TEN_MINUTE_MAIL_DOMAINS: tuple[str, ...] = (
    '10minutemail.com',
    '10minutemail.net',
    '10minutemail.org',
    '10minutemail.co.uk',
    '10minutemail.de',
    '10minemail.com',
)

# Guerrilla Mail publica el buzón en varios dominios, no solo en guerrillamail.com.
GUERRILLAMAIL_DOMAINS: tuple[str, ...] = (
    'guerrillamail.com',
    'guerrillamail.net',
    'guerrillamail.org',
    'guerrillamail.biz',
    'guerrillamail.de',
    'guerrillamail.info',
    'guerrillamailblock.com',
    'grr.la',
    'sharklasers.com',
    'pokemail.net',
    'spam4.me',
)

YOPMAIL_DOMAINS: tuple[str, ...] = (
    'yopmail.com',
    'yopmail.fr',
    'yopmail.net',
    'yopmail.org',
    'cool.fr.nf',
    'jetable.fr.nf',
    'jetable.org',
    'jetable.com',
    'jetable.net',
    'nospam.ze.tc',
    'nomail.xl.cx',
    'mega.zik.dj',
    'speed.1s.fr',
    'courriel.fr.nf',
    'moncourrier.fr.nf',
    'monemail.fr.nf',
    'monmail.fr.nf',
)

TRASHMAIL_DOMAINS: tuple[str, ...] = (
    'trashmail.com',
    'trashmail.de',
    'trashmail.net',
    'trashmail.org',
    'trashmail.me',
    'trashmail.io',
    'trashmail.ws',
    'trash-mail.com',
    'trash-mail.at',
    'trash-mail.de',
    'trashymail.com',
    'trashymail.net',
)

GETNADA_DOMAINS: tuple[str, ...] = (
    'getnada.com',
    'nada.email',
    'getairmail.com',
    'dropjar.com',
)

OTHER_DISPOSABLE_DOMAINS: tuple[str, ...] = (
    'dispostable.com',
    'maildrop.cc',
    'throwawaymail.com',
    'throwaway.email',
    'fakeinbox.com',
    'fakeinbox.net',
    'fakemail.net',
    'fakemailgenerator.com',
    'mailnesia.com',
    'mohmal.com',
    'moakt.com',
    'emailondeck.com',
    'emailfake.com',
    'generator.email',
    'mintemail.com',
    'mytemp.email',
    'discard.email',
    'discardmail.com',
    'discardmail.de',
    'mailcatch.com',
    'inboxkitten.com',
    'mailnull.com',
    'mailforspam.com',
    'spamgourmet.com',
    'spamgourmet.net',
    'spamgourmet.org',
    'spamdecoy.net',
    'burnermail.io',
)

DISPOSABLE_EMAIL_DOMAINS: frozenset[str] = frozenset(
    domain.lower()
    for domain in (
        MAILINATOR_DOMAINS
        + TEMPMAIL_DOMAINS
        + TEN_MINUTE_MAIL_DOMAINS
        + GUERRILLAMAIL_DOMAINS
        + YOPMAIL_DOMAINS
        + TRASHMAIL_DOMAINS
        + GETNADA_DOMAINS
        + OTHER_DISPOSABLE_DOMAINS
    )
)


class DisposableEmailChecker:
    """Dice si un correo cae en un dominio desechable conocido."""

    def domain_of(self, email: str) -> str:
        """Devuelve el dominio en minúsculas, o vacío si el texto no trae uno."""
        text = email.strip().lower()
        if '@' not in text:
            return ''
        local, domain = text.rsplit('@', maxsplit=1)
        domain = domain.strip().rstrip('.')
        if local.strip() == '' or domain == '' or '.' not in domain:
            return ''
        return domain

    def is_disposable(self, email: str) -> bool:
        """Verdadero si el dominio, o un padre suyo, está en la lista.

        mailinator.com y foo.mailinator.com coinciden. notmailinator.com
        y mailinator.com.example.com no, porque el dominio de la lista
        tiene que ser el dominio entero o un sufijo separado por puntos.
        """
        domain = self.domain_of(email)
        if domain == '':
            return False
        labels = domain.split('.')
        # El último candidato siempre tiene al menos dos etiquetas, así
        # un TLD suelto no puede coincidir por accidente.
        for start in range(len(labels) - 1):
            candidate = '.'.join(labels[start:])
            if candidate in DISPOSABLE_EMAIL_DOMAINS:
                return True
        return False
