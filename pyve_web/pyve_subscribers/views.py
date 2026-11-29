from django.contrib import messages
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _

from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm
from pyve_web.pyve_subscribers.models import PyVESubscriberModel


def subscriber_new(request):
    if request.method == 'POST':
        form = PyVESubscriberModelForm(request.POST)
        if form.is_valid():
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
        else:
            # A ver si el único problema es que el correo ya estaba.
            email_errors = form.errors.get('email', [])

            is_duplicate = False
            for error in email_errors:
                if 'unique' in str(error).lower() or 'exists' in str(error).lower() or 'existe' in str(error).lower():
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


def verify_email(request, token):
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
