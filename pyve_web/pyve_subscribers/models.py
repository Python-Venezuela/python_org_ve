from uuid import uuid4

from django.conf import settings
from django.core.mail import mail_admins, send_mail
from django.core.serializers.json import DjangoJSONEncoder
from django.core.signing import TimestampSigner
from django.db import models
from django.db.models import Model
from django.db.models.signals import post_save
from django.template.loader import render_to_string
from django.urls import reverse

from pyve_web.pyve_site.core.brand import email_wordmark_url
from django.utils.translation import gettext_lazy as _
from django_countries.fields import CountryField

PREFIX = '[PyVE] ' if settings.IS_PROD else '[PyVE DEV] '


class PyVESubscriberModel(Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    first_name = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('Nombre'))
    last_name = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('Apellido'))
    email = models.EmailField(unique=True, verbose_name=_('Correo Electrónico'))
    country = CountryField(null=True, blank=True, verbose_name=_('País'))
    verified = models.BooleanField(default=False, verbose_name=_('Verificado'))
    active = models.BooleanField(default=True, verbose_name=_('Activo'))
    source = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('Origen del suscriptor'))
    created = models.DateTimeField(auto_now_add=True, verbose_name=_('Fecha de creación'))
    updated = models.DateTimeField(auto_now=True, verbose_name=_('Fecha de actualización'))
    data = models.JSONField(
        default=dict, blank=True, null=True, encoder=DjangoJSONEncoder, verbose_name=_('Datos adicionales')
    )

    class Meta:
        verbose_name = _('Suscriptor PyVE')
        verbose_name_plural = _('Suscriptores PyVE')
        indexes = [
            models.Index(fields=['active']),
            models.Index(fields=['verified']),
            models.Index(fields=['created']),
            models.Index(fields=['updated']),
            models.Index(fields=['source']),
            models.Index(fields=['country']),
        ]

    def __str__(self):
        return f'Subscriber: {self.first_name} {self.last_name} ({self.email})'

    def send_verification_email(self, request=None):
        signer = TimestampSigner()
        token = signer.sign(str(self.uuid))

        # Arma la URL de verificación.
        path = reverse('pyve_subscribers:verify-email', kwargs={'token': token})
        if request:
            verify_url = request.build_absolute_uri(path)
        else:
            # Si no hay petición (pruebas o señales), se arma la URL con la base del admin.
            verify_url = f'{settings.WAGTAILADMIN_BASE_URL}{path}'

        context = {
            'subscriber': self,
            'verify_url': verify_url,
            'logo_url': email_wordmark_url(),
        }

        mail_subject = PREFIX + _('Verifica tu correo electrónico')
        html_message = render_to_string('pyve_subscribers/email/verification_email.html', context)
        plain_message = render_to_string('pyve_subscribers/email/verification_email.txt', context)

        send_mail(
            subject=mail_subject,
            message=plain_message,
            from_email=settings.CICD_PYVE_FROM_EMAIL,
            recipient_list=[self.email],
            html_message=html_message,
        )

    def send_welcome_email(self):
        if self.verified:
            mail_subject = PREFIX + _('¡Bienvenido a Python Venezuela!')
            context = {'subscriber': self, 'logo_url': email_wordmark_url()}
            html_message = render_to_string('pyve_subscribers/email/welcome_email.html', context)
            plain_message = render_to_string('pyve_subscribers/email/welcome_email.txt', context)

            send_mail(
                subject=mail_subject,
                message=plain_message,
                from_email=settings.CICD_PYVE_FROM_EMAIL,
                recipient_list=[self.email],
                html_message=html_message,
            )

    def send_new_subscriber_admin_notification(self):
        mail_subject = _('Nuevo Suscriptor')
        html_message = render_to_string('pyve_subscribers/email/notification_new_subscriber.html', {'subscriber': self})
        plain_message = render_to_string('pyve_subscribers/email/notification_new_subscriber.txt', {'subscriber': self})

        mail_admins(
            subject=mail_subject,
            message=plain_message,
            html_message=html_message,
        )


def subscriber_post_save(instance: PyVESubscriberModel, created, **kwargs):
    if created and not instance.verified:
        instance.send_verification_email()

    if created:
        instance.send_new_subscriber_admin_notification()


post_save.connect(subscriber_post_save, sender=PyVESubscriberModel)
