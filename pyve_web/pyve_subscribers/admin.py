"""Admin de la lista de suscriptores y las acciones para reenviar correos."""

from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils.translation import gettext as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel

admin.site.site_header = 'PyVE Admin'
admin.site.index_title = _('Panel de Administración de PyVE')


class PyVESubscriberModelAdmin(admin.ModelAdmin):
    """Ficha de la lista en el admin, con las acciones para reenviar correos."""

    list_display = ['email', 'first_name', 'last_name', 'verified', 'active', 'source', 'created', 'updated']
    list_filter = ['source', 'verified', 'active', 'created', 'updated']
    search_fields = ['email', 'first_name', 'last_name']
    readonly_fields = ['uuid', 'created', 'updated']
    ordering = ('-created',)

    actions = [
        'send_welcome_email',
        'send_verification_email',
        'send_new_subscriber_admin_notification',
        'send_whatsapp_invite_email',
    ]

    def send_welcome_email(self, request, queryset):
        for subscriber in queryset:
            subscriber.send_welcome_email()

    send_welcome_email.short_description = _('Enviar email de bienvenida')

    def send_verification_email(self, request, queryset):
        for subscriber in queryset:
            subscriber.send_verification_email()

    send_verification_email.short_description = _('Enviar email de verificación')

    def send_new_subscriber_admin_notification(self, request, queryset):
        for subscriber in queryset:
            subscriber.send_new_subscriber_admin_notification()

    send_new_subscriber_admin_notification.short_description = _(
        'Enviar notificación de nuevo suscriptor al administrador'
    )

    def send_whatsapp_invite_email(
        self,
        request: HttpRequest,
        queryset: QuerySet[PyVESubscriberModel],
    ) -> None:
        """Manda la invitación a quienes pueden recibirla y cuenta el resto."""
        sent = 0
        skipped = 0
        for subscriber in queryset:
            if subscriber.send_whatsapp_invite_email():
                sent += 1
            else:
                skipped += 1

        notice = _('Invitaciones a WhatsApp enviadas: %(sent)s. Omitidas: %(skipped)s.') % {
            'sent': sent,
            'skipped': skipped,
        }
        self.message_user(request=request, message=notice)

    send_whatsapp_invite_email.short_description = _('Enviar invitación a WhatsApp')


admin.site.register(PyVESubscriberModel, PyVESubscriberModelAdmin)
