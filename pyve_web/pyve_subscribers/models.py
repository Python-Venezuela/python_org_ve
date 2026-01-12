from uuid import uuid4

from django.conf import settings
from django.core.mail import send_mail
from django.core.signing import TimestampSigner
from django.db import models
from django.db.models import Model
from django.db.models.signals import post_save
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class PyVESubscriberModel(Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    first_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(unique=True)
    verified = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'PyVE Subscriber'
        verbose_name_plural = 'PyVE Subscribers'
        indexes = [
            models.Index(fields=['active']),
            models.Index(fields=['verified']),
        ]

    def send_verification_email(self, request=None):
        signer = TimestampSigner()
        token = signer.sign(str(self.uuid))

        # Build verification URL
        path = reverse('pyve_subscribers:verify-email', kwargs={'token': token})
        if request:
            verify_url = request.build_absolute_uri(path)
        else:
            # Fallback for when request is not available (e.g. tests or signals)
            verify_url = f'{settings.WAGTAILADMIN_BASE_URL}{path}'

        context = {
            'subscriber': self,
            'verify_url': verify_url,
        }

        mail_subject = _('[PyVE] Verifica tu correo electrónico')
        html_message = render_to_string('pyve_subscribers/email/verification_email.html', context)
        plain_message = render_to_string('pyve_subscribers/email/verification_email.txt', context)

        send_mail(
            subject=mail_subject,
            message=plain_message,
            from_email=settings.PYVE_FROM_EMAIL,
            recipient_list=[self.email],
            html_message=html_message,
        )

    def send_welcome_email(self):
        mail_subject = _('[PyVE] ¡Bienvenido a Python Venezuela!')
        context = {'subscriber': self}
        html_message = render_to_string('pyve_subscribers/email/welcome_email.html', context)
        plain_message = render_to_string('pyve_subscribers/email/welcome_email.txt', context)

        send_mail(
            subject=mail_subject,
            message=plain_message,
            from_email=settings.PYVE_FROM_EMAIL,
            recipient_list=[self.email],
            html_message=html_message,
        )


def subscriber_post_save(instance: PyVESubscriberModel, created, **kwargs):
    if created and not instance.verified:
        instance.send_verification_email()


post_save.connect(subscriber_post_save, sender=PyVESubscriberModel)
