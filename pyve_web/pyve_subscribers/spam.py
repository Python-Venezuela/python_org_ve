"""Protección del formulario público de la lista contra envíos de bots.

El mixin agrega el campo trampa, el tope por IP y el rechazo de correos
temporales. El campo trampa no es type=hidden: se esconde con CSS para
que un bot que rellena todo lo visible igual lo llene.
"""

from __future__ import annotations

import logging
from typing import Any

from django.core.exceptions import ValidationError
from django.forms import CharField, TextInput
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from pyve_web.pyve_subscribers.disposable_emails import DisposableEmailChecker
from pyve_web.pyve_subscribers.rate_limit import SignupRateLimiter

logger = logging.getLogger(__name__)

RATE_LIMIT_MESSAGE = 'Ya intentaste varias veces desde esta conexión. Espera una hora y vuelve a apuntarte.'
DISPOSABLE_EMAIL_MESSAGE = 'Ese correo es temporal y no lo podemos anotar. Usa uno personal o del trabajo.'


class SpamProtectionFormMixin:
    """Pone el campo trampa, el tope por IP y el filtro de correos temporales."""

    HONEYPOT_FIELD_NAME = 'company_website'
    OFFSCREEN_CLASS = 'signup-offscreen'

    def __init__(self, *args: object, client_ip: str = '', **kwargs: object) -> None:
        """Guarda la IP y deja que el formulario del modelo arme sus campos."""
        self.client_ip = client_ip
        self.honeypot_tripped = False
        self.rate_limited = False
        self.rate_limit_counted = False
        self.disposable_email_rejected = False
        super().__init__(*args, **kwargs)
        self.install_honeypot()

    def install_honeypot(self) -> None:
        """Agrega el campo que una persona no ve y un bot suele rellenar.

        autocomplete y tabindex lo dejan fuera del teclado y de los
        autocompletados. aria-hidden le pide al lector de pantalla que lo salte.
        """
        self.fields[self.HONEYPOT_FIELD_NAME] = CharField(
            required=False,
            label=_('Sitio web'),
            widget=TextInput(
                attrs={
                    'class': self.OFFSCREEN_CLASS,
                    'autocomplete': 'off',
                    'tabindex': '-1',
                    'aria-hidden': 'true',
                }
            ),
        )

    def honeypot_is_filled(self) -> bool:
        """Verdadero si en el campo trampa llegó algo que no sea espacio en blanco."""
        raw = self.data.get(self.HONEYPOT_FIELD_NAME) if hasattr(self, 'data') else None
        if raw is None:
            return False
        return str(raw).strip() != ''

    def record_quiet_rejection(self) -> None:
        """Deja constancia del rechazo y cuenta el intento, sin mostrar un error.

        El aviso de éxito lo pone la vista. Aquí no se guarda a nadie y no se arma un error
        de formulario, para que la respuesta que ve el bot sea la de un alta normal.
        """
        self.honeypot_tripped = True
        logger.info(
            'Lista: envío rechazado en silencio porque el campo trampa venía lleno. IP %s.',
            self.client_ip or 'desconocida',
        )
        if self.rate_limit_counted:
            return
        self.rate_limit_counted = True
        SignupRateLimiter().allow(self.client_ip)

    def rate_limit_message(self) -> str:
        """Texto para quien ya mandó el formulario demasiadas veces en esta hora."""
        return gettext(RATE_LIMIT_MESSAGE)

    def disposable_email_message(self) -> str:
        """Texto para quien dejó un correo de un servicio temporal."""
        return gettext(DISPOSABLE_EMAIL_MESSAGE)

    def apply_rate_limit(self) -> None:
        """Cuenta este envío una sola vez y, si se pasa, deja el error en el formulario."""
        if self.rate_limit_counted:
            if self.rate_limited:
                self.add_error(field=None, error=self.rate_limit_message())
            return
        self.rate_limit_counted = True
        if SignupRateLimiter().allow(self.client_ip):
            return
        self.rate_limited = True
        self.add_error(field=None, error=self.rate_limit_message())

    def clean_email(self) -> str:
        """Rechaza el correo si el dominio es temporal, antes de guardarlo."""
        email = self.cleaned_data.get('email', '')
        if not isinstance(email, str):
            email = ''
        if DisposableEmailChecker().is_disposable(email):
            self.disposable_email_rejected = True
            raise ValidationError(self.disposable_email_message())
        return email

    def clean(self) -> dict[str, Any]:
        """Aplica el tope por IP cuando el campo trampa vino vacío.

        Si el campo trampa tiene texto, no se agrega un error: la vista
        responde con el aviso de éxito y no guarda.
        """
        cleaned = super().clean()
        if self.honeypot_is_filled():
            self.honeypot_tripped = True
            return cleaned
        self.apply_rate_limit()
        return cleaned
