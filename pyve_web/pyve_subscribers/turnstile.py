"""Cloudflare Turnstile check for the public mailing-list form.

The widget posts cf-turnstile-response. This module asks
https://challenges.cloudflare.com/turnstile/v0/siteverify whether that
token is real, and the view does it before any subscriber row is written.
The keys are CICD_TURNSTILE_SITE_KEY and CICD_TURNSTILE_SECRET_KEY.
Production always asks. Dev and the test suite skip the question only
when both keys are empty, and they log a warning when they do.

The site does not send a Content-Security-Policy header, so the
challenges.cloudflare.com script and frame are not blocked. A future
policy has to allow that host in script-src, frame-src, and connect-src.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.http import HttpRequest

logger = logging.getLogger(__name__)

TURNSTILE_SITEVERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'
TURNSTILE_TIMEOUT_SECONDS = 4
TURNSTILE_TOKEN_FIELD = 'cf-turnstile-response'
TURNSTILE_SITE_KEY_NAME = 'CICD_TURNSTILE_SITE_KEY'
TURNSTILE_SECRET_KEY_NAME = 'CICD_TURNSTILE_SECRET_KEY'
TURNSTILE_REJECTION_MESSAGE = 'No pudimos comprobar que eres una persona. Recarga la página y vuelve a apuntarte.'


class TurnstileVerdict:
    """What the gate told the view. accepted means a row may be written."""

    def __init__(self, accepted: bool, skipped: bool, reason: str) -> None:
        """Stores the answer and a short reason for the logs and the tests."""
        self.accepted = accepted
        self.skipped = skipped
        self.reason = reason


class TurnstileVerifier:
    """Reads the keys, decides if this process may skip, and calls siteverify."""

    def read_setting(self, name: str) -> str:
        """Returns one Django setting, stripped. A missing one is empty."""
        raw = getattr(settings, name, '')
        if not isinstance(raw, str):
            return ''
        return raw.strip()

    def site_key(self) -> str:
        """Public key embedded in the widget. Empty when the env var is unset."""
        return self.read_setting(TURNSTILE_SITE_KEY_NAME)

    def secret_key(self) -> str:
        """Secret sent to siteverify. Empty when the env var is unset."""
        return self.read_setting(TURNSTILE_SECRET_KEY_NAME)

    def keys_are_set(self) -> bool:
        """True when both the widget and the server check have a key."""
        return bool(self.site_key() and self.secret_key())

    def running_in_production(self) -> bool:
        """True on the production settings module.

        A missing IS_PROD flag counts as production, so a forgotten flag
        cannot open a hole. Dev and the test suite set it to False.
        """
        return bool(getattr(settings, 'IS_PROD', True))

    def skip_is_allowed(self) -> bool:
        """Dev and tests may skip only when both keys are empty.

        Production never skips, even when the keys were forgotten.
        One key without the other is a broken setup, so it does not skip.
        """
        if self.running_in_production():
            return False
        return self.site_key() == '' and self.secret_key() == ''

    def token_from(self, data: object) -> str:
        """Pulls cf-turnstile-response off the POST body. Missing is empty."""
        getter = getattr(data, 'get', None)
        if getter is None:
            return ''
        raw = getter(TURNSTILE_TOKEN_FIELD, '')
        if raw is None:
            return ''
        if isinstance(raw, (list, tuple)):
            raw = raw[-1] if raw else ''
        return str(raw).strip()

    def verdict(self, token: str, remote_ip: str) -> TurnstileVerdict:
        """Accepts, rejects, or skips. A skip is logged. A failure writes nothing."""
        if self.skip_is_allowed():
            logger.warning(
                'Turnstile: verificación omitida porque CICD_TURNSTILE_SITE_KEY y '
                'CICD_TURNSTILE_SECRET_KEY no están definidas. Solo se permite fuera de producción.'
            )
            return TurnstileVerdict(accepted=True, skipped=True, reason='keys-unset')

        if not self.keys_are_set():
            logger.error(
                'Turnstile: faltan las claves y la verificación no se puede omitir. '
                'El alta se rechazó y no se guardó a nadie.'
            )
            return TurnstileVerdict(accepted=False, skipped=False, reason='keys-missing')

        if not token:
            return TurnstileVerdict(accepted=False, skipped=False, reason='missing-token')

        return self.ask_cloudflare(token=token, remote_ip=remote_ip)

    def ask_cloudflare(self, token: str, remote_ip: str) -> TurnstileVerdict:
        """Posts the secret, the token, and the client IP. Failures reject.

        A timeout, a network error, a body that is not JSON, and
        success=false all reject. Nothing here writes a subscriber.
        """
        payload = urllib.parse.urlencode(
            {
                'secret': self.secret_key(),
                'response': token,
                'remoteip': remote_ip,
            }
        ).encode('utf-8')
        request = urllib.request.Request(
            url=TURNSTILE_SITEVERIFY_URL,
            data=payload,
            method='POST',
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
        )
        try:
            with urllib.request.urlopen(request, timeout=TURNSTILE_TIMEOUT_SECONDS) as response:
                body = response.read()
        except (urllib.error.URLError, TimeoutError, OSError):
            logger.warning('Turnstile: siteverify no respondió. El alta se rechazó.')
            return TurnstileVerdict(accepted=False, skipped=False, reason='network')

        try:
            parsed = json.loads(body.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning('Turnstile: siteverify devolvió un cuerpo que no es JSON. El alta se rechazó.')
            return TurnstileVerdict(accepted=False, skipped=False, reason='bad-response')

        if not isinstance(parsed, dict) or parsed.get('success') is not True:
            error_codes = parsed.get('error-codes') if isinstance(parsed, dict) else None
            logger.info('Turnstile: token rechazado. Códigos %s.', error_codes)
            return TurnstileVerdict(accepted=False, skipped=False, reason='invalid')

        return TurnstileVerdict(accepted=True, skipped=False, reason='ok')


class TurnstileWidgetContext:
    """Public site key for every template that renders the signup form."""

    def context(self, request: HttpRequest) -> dict[str, str]:
        """Adds turnstile_site_key for this request. An empty value hides the widget."""
        return {'turnstile_site_key': TurnstileVerifier().site_key()}


def turnstile_widget(request: HttpRequest) -> dict[str, str]:
    """Context processor Django calls on each render."""
    return TurnstileWidgetContext().context(request=request)
