"""Ficha de quien se apunta a la lista, y los correos que salen de ahí.

El prefijo del asunto se arma al enviar. Así un cambio de entorno no se
queda pegado al momento en que Python importó este módulo.
"""

from uuid import uuid4

from django.conf import settings
from django.core.mail import mail_admins, send_mail
from django.core.serializers.json import DjangoJSONEncoder
from django.core.signing import TimestampSigner
from django.db import models
from django.db.models import Model
from django.db.models.signals import post_save
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
from django_countries.fields import CountryField

from pyve_web.pyve_site.core.brand import email_wordmark_url

PRODUCTION_SUBJECT_PREFIX = '[PyVE] '
DEVELOPMENT_SUBJECT_PREFIX = '[DEV PyVE] '


def subscriber_subject_prefix() -> str:
    """Prefijo del asunto según el entorno, leído en el momento de enviar.

    Producción usa [PyVE]. Cualquier otro entorno usa [DEV PyVE].
    """
    if settings.IS_PROD:
        return PRODUCTION_SUBJECT_PREFIX
    return DEVELOPMENT_SUBJECT_PREFIX


class PyVESubscriberModel(Model):
    """Persona apuntada a la lista. El correo se confirma antes de la bienvenida."""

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

    def __str__(self) -> str:
        """Nombre y correo, para el admin y para la shell."""
        return f'Subscriber: {self.first_name} {self.last_name} ({self.email})'

    def send_verification_email(self, request: HttpRequest | None = None) -> None:
        """Manda el enlace para confirmar el correo. Todavía no es la bienvenida."""
        signer = TimestampSigner()
        token = signer.sign(str(self.uuid))

        # Arma la URL de verificación.
        path = reverse(viewname='pyve_subscribers:verify-email', kwargs={'token': token})
        if request:
            verify_url = request.build_absolute_uri(location=path)
        else:
            # Si no hay petición (pruebas o señales), se arma la URL con la base del admin.
            verify_url = f'{settings.WAGTAILADMIN_BASE_URL}{path}'

        context = {
            'subscriber': self,
            'verify_url': verify_url,
            'logo_url': email_wordmark_url(),
        }

        mail_subject = subscriber_subject_prefix() + gettext('Verifica tu correo electrónico')
        html_message = render_to_string(
            template_name='pyve_subscribers/email/verification_email.html',
            context=context,
        )
        plain_message = render_to_string(
            template_name='pyve_subscribers/email/verification_email.txt',
            context=context,
        )

        send_mail(
            subject=mail_subject,
            message=plain_message,
            from_email=settings.CICD_PYVE_FROM_EMAIL,
            recipient_list=[self.email],
            html_message=html_message,
        )

    def send_welcome_email(self) -> None:
        """Manda la bienvenida solo cuando el correo ya está verificado."""
        if self.verified:
            mail_subject = subscriber_subject_prefix() + gettext('¡Bienvenido a Python Venezuela!')
            context = {'subscriber': self, 'logo_url': email_wordmark_url()}
            html_message = render_to_string(
                template_name='pyve_subscribers/email/welcome_email.html',
                context=context,
            )
            plain_message = render_to_string(
                template_name='pyve_subscribers/email/welcome_email.txt',
                context=context,
            )

            send_mail(
                subject=mail_subject,
                message=plain_message,
                from_email=settings.CICD_PYVE_FROM_EMAIL,
                recipient_list=[self.email],
                html_message=html_message,
            )

    def send_whatsapp_invite_email(self) -> bool:
        """Invita a entrar al grupo de WhatsApp y nada más.

        No sale si el enlace está vacío, si el correo no está verificado
        o si la persona ya no está activa en la lista. Devuelve True cuando
        el correo sí se mandó.
        """
        group_url = str(settings.WHATSAPP_GROUP_URL or '').strip()
        if not group_url or not self.verified or not self.active:
            return False

        mail_subject = subscriber_subject_prefix() + gettext('Únete a la comunidad de Python Venezuela en WhatsApp')
        context = {
            'subscriber': self,
            'logo_url': email_wordmark_url(),
            'whatsapp_url': group_url,
        }
        html_message = render_to_string(
            template_name='pyve_subscribers/email/whatsapp_invite_email.html',
            context=context,
        )
        plain_message = render_to_string(
            template_name='pyve_subscribers/email/whatsapp_invite_email.txt',
            context=context,
        )
        send_mail(
            subject=mail_subject,
            message=plain_message,
            from_email=settings.CICD_PYVE_FROM_EMAIL,
            recipient_list=[self.email],
            html_message=html_message,
        )
        return True

    def send_new_subscriber_admin_notification(self) -> None:
        """Avisa a los administradores. El prefijo lo pone EMAIL_SUBJECT_PREFIX."""
        mail_subject = gettext('Nuevo Suscriptor')
        notice_context = {'subscriber': self}
        html_message = render_to_string(
            template_name='pyve_subscribers/email/notification_new_subscriber.html',
            context=notice_context,
        )
        plain_message = render_to_string(
            template_name='pyve_subscribers/email/notification_new_subscriber.txt',
            context=notice_context,
        )

        mail_admins(
            subject=mail_subject,
            message=plain_message,
            html_message=html_message,
        )

    def confirm_email(self) -> bool:
        """Confirm the address once, send the welcome, and tell the admin.

        Returns True the first time. A second call leaves the row alone and
        sends nothing, so the admin hears about each subscriber once.
        """
        if self.verified:
            return False
        self.verified = True
        self.save()
        self.send_welcome_email()
        self.send_new_subscriber_admin_notification()
        return True


def subscriber_post_save(instance: PyVESubscriberModel, created: bool, **kwargs: object) -> None:
    """Al crear la ficha, pide la verificación.

    El aviso al administrador no sale aquí. Sale en confirm_email, cuando
    la persona abre el enlace, y solo esa vez. La bienvenida tampoco sale
    al guardar la ficha.
    """
    if created and not instance.verified:
        instance.send_verification_email()


post_save.connect(receiver=subscriber_post_save, sender=PyVESubscriberModel)
