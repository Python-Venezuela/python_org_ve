from django.contrib import admin
from django.utils.translation import gettext as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel

admin.site.site_header = 'PyVE Admin'
admin.site.index_title = _('Panel de Administración de PyVE')


class PyVESubscriberModelAdmin(admin.ModelAdmin):
    list_display = ['email', 'first_name', 'last_name', 'verified', 'active', 'source', 'created', 'updated']
    list_filter = ['source', 'verified', 'active', 'created', 'updated']
    search_fields = ['email', 'first_name', 'last_name']
    readonly_fields = ['uuid', 'created', 'updated']
    ordering = ('-created',)

    actions = ['send_welcome_email', 'send_verification_email', 'send_new_subscriber_admin_notification']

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

    send_new_subscriber_admin_notification.short_description = _('Enviar notificación de nuevo suscriptor al administrador')


admin.site.register(PyVESubscriberModel, PyVESubscriberModelAdmin)
