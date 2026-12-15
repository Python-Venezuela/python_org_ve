"""Altas de la lista y la confirmación del correo.

El formulario público pasa por Turnstile y por la protección contra spam antes de guardar.
"""

from django.contrib import messages
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _

from pyve_web.pyve_subscribers.client_ip import ClientIpResolver
from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm
from pyve_web.pyve_subscribers.models import PyVESubscriberModel
from pyve_web.pyve_subscribers.turnstile import TURNSTILE_REJECTION_MESSAGE, TurnstileVerifier


class SubscriberSignup:
    """Saves a public signup.

    A new address stores the name and country from the form. An address that
    is already on the list keeps the name and country it has. The post does
    not prove who typed it, so a second submit leaves those fields alone.
    The later values are not applied when the link is clicked: that click is
    when the admin is told, and the notice would then carry the unproven name.
    """

    def __init__(
        self,
        email: str,
        first_name: str | None,
        last_name: str | None,
        country: str | None,
        source: str | None,
    ) -> None:
        """Remember the posted fields. Nothing is written until save."""
        self.email = email
        self.first_name = first_name
        self.last_name = last_name
        self.country = country
        self.source = source

    def save(self) -> PyVESubscriberModel:
        """Return the row for this email. Create it only when it is new."""
        existing = PyVESubscriberModel.objects.filter(email=self.email).first()
        if existing is not None:
            return existing
        try:
            with transaction.atomic():
                return PyVESubscriberModel.objects.create(
                    email=self.email,
                    first_name=self.first_name,
                    last_name=self.last_name,
                    country=self.country,
                    source=self.source,
                )
        except IntegrityError:
            return PyVESubscriberModel.objects.get(email=self.email)


def subscriber_new(request: HttpRequest) -> HttpResponseRedirect:
    """Anota a la persona o le dice qué falló, y vuelve a la página de donde vino."""
    if request.method == 'POST':
        client_ip = ClientIpResolver().from_request(request)
        form = PyVESubscriberModelForm(request.POST, client_ip=client_ip)
        if form.honeypot_is_filled():
            # El bot ve el mismo aviso de un alta nueva. No se guarda nada y no sale correo.
            form.record_quiet_rejection()
            messages.success(
                request,
                _('¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.'),
            )
        else:
            # Turnstile corre antes de cualquier alta. El tope y el correo temporal
            # siguen contando, porque is_valid se llama igual.
            verifier = TurnstileVerifier()
            verdict = verifier.verdict(
                token=verifier.token_from(data=request.POST),
                remote_ip=client_ip,
            )
            form_is_valid = form.is_valid()
            if not verdict.accepted:
                messages.error(request, _(TURNSTILE_REJECTION_MESSAGE))
            elif form_is_valid:
                subscriber = SubscriberSignup(
                    email=form.cleaned_data['email'],
                    first_name=form.cleaned_data.get('first_name'),
                    last_name=form.cleaned_data.get('last_name'),
                    country=form.cleaned_data.get('country'),
                    source=form.cleaned_data.get('source'),
                ).save()
                if not subscriber.verified:
                    messages.success(
                        request, _('¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.')
                    )
                else:
                    messages.success(request, _('Tus datos han sido actualizados. ¡Gracias por seguir con nosotros!'))
            elif form.rate_limited:
                messages.error(request, form.rate_limit_message())
            elif form.disposable_email_rejected:
                messages.error(request, form.disposable_email_message())
            else:
                # A ver si el único problema es que el correo ya estaba.
                email_errors = form.errors.get('email', [])

                is_duplicate = False
                for error in email_errors:
                    if (
                        'unique' in str(error).lower()
                        or 'exists' in str(error).lower()
                        or 'existe' in str(error).lower()
                    ):
                        is_duplicate = True
                        break

                if is_duplicate and len(form.errors) == 1:
                    # El correo ya normalizado es el que chocó con la ficha. El valor
                    # crudo solo se usa si el formulario no lo dejó en cleaned_data.
                    email = form.cleaned_data.get('email') or form.data.get('email')
                    first_name = form.cleaned_data.get('first_name')
                    last_name = form.cleaned_data.get('last_name')
                    country = form.cleaned_data.get('country')
                    source = form.cleaned_data.get('source')
                    if email:
                        subscriber = SubscriberSignup(
                            email=email,
                            first_name=first_name,
                            last_name=last_name,
                            country=country,
                            source=source,
                        ).save()
                        if not subscriber.verified:
                            subscriber.send_verification_email(request)
                            messages.success(
                                request,
                                _('¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.'),
                            )
                        else:
                            messages.success(
                                request, _('Tus datos han sido actualizados. ¡Gracias por seguir con nosotros!')
                            )
                    else:
                        messages.error(request, _('Hubo un error en el formulario. Por favor, revisa los datos.'))
                else:
                    messages.error(request, _('Hubo un error en el formulario. Por favor, revisa los datos.'))

    next = request.GET.get('next') or request.POST.get('next') or None
    if next:
        return redirect(next)
    return redirect(reverse('wagtail_serve', args=['']))


def verify_email(request: HttpRequest, token: str) -> HttpResponseRedirect:
    """Confirma el correo si el enlace sigue vigente.

    La primera vez manda la bienvenida y avisa al administrador.
    Si ya estaba verificado, no manda ningún correo.
    """
    signer = TimestampSigner()
    try:
        subscriber_uuid = signer.unsign(token, max_age=2592000)
        subscriber = PyVESubscriberModel.objects.get(uuid=subscriber_uuid)
        if subscriber.confirm_email():
            messages.success(request, _('¡Tu correo ha sido verificado! Bienvenido a Python Venezuela.'))
        else:
            messages.info(request, _('Tu correo ya ha sido verificado anteriormente.'))
    except (BadSignature, SignatureExpired, PyVESubscriberModel.DoesNotExist):
        messages.error(request, _('El enlace de verificación es inválido o ha expirado.'))

    return redirect(reverse('wagtail_serve', args=['']))
