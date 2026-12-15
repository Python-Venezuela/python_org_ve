"""Altas de la lista y la confirmación del correo.

El formulario público pasa por Turnstile y por la protección contra spam antes de guardar.
"""

from django.contrib import messages
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _

from pyve_web.pyve_subscribers.client_ip import ClientIpResolver
from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm
from pyve_web.pyve_subscribers.models import PyVESubscriberModel
from pyve_web.pyve_subscribers.turnstile import TURNSTILE_REJECTION_MESSAGE, TurnstileVerifier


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
            # Turnstile corre antes de cualquier alta o actualización. El tope y el
            # correo temporal siguen contando, porque is_valid se llama igual.
            verifier = TurnstileVerifier()
            verdict = verifier.verdict(
                token=verifier.token_from(data=request.POST),
                remote_ip=client_ip,
            )
            form_is_valid = form.is_valid()
            if not verdict.accepted:
                messages.error(request, _(TURNSTILE_REJECTION_MESSAGE))
            elif form_is_valid:
                email = form.cleaned_data.get('email')
                first_name = form.cleaned_data.get('first_name')
                last_name = form.cleaned_data.get('last_name')
                country = form.cleaned_data.get('country')
                source = form.cleaned_data.get('source')
                subscriber, created = PyVESubscriberModel.objects.update_or_create(
                    email=email,
                    defaults={
                        'first_name': first_name,
                        'last_name': last_name,
                        'country': country,
                        'source': source,
                    },
                )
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
                    email = form.data.get('email')
                    first_name = form.cleaned_data.get('first_name')
                    last_name = form.cleaned_data.get('last_name')
                    country = form.cleaned_data.get('country')
                    source = form.cleaned_data.get('source')
                    if email:
                        subscriber, created = PyVESubscriberModel.objects.update_or_create(
                            email=email,
                            defaults={
                                'first_name': first_name,
                                'last_name': last_name,
                                'country': country,
                                'source': source,
                            },
                        )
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
    """Confirma el correo si el enlace sigue vigente y, la primera vez, manda la bienvenida."""
    signer = TimestampSigner()
    try:
        subscriber_uuid = signer.unsign(token, max_age=2592000)
        subscriber = PyVESubscriberModel.objects.get(uuid=subscriber_uuid)
        if not subscriber.verified:
            subscriber.verified = True
            subscriber.save()
            subscriber.send_welcome_email()
            messages.success(request, _('¡Tu correo ha sido verificado! Bienvenido a Python Venezuela.'))
        else:
            messages.info(request, _('Tu correo ya ha sido verificado anteriormente.'))
    except (BadSignature, SignatureExpired, PyVESubscriberModel.DoesNotExist):
        messages.error(request, _('El enlace de verificación es inválido o ha expirado.'))

    return redirect(reverse('wagtail_serve', args=['']))
