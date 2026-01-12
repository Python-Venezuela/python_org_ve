from django.contrib import admin
from django.utils.translation import gettext as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel

admin.site.site_header = 'PyVE Admin'
admin.site.index_title = _('Panel de Administración de PyVE')


class PyVESubscriberModelAdmin(admin.ModelAdmin):
    list_display = ['email', 'first_name', 'last_name', 'verified', 'active', 'created', 'updated']
    list_filter = ['verified', 'active', 'created', 'updated']
    search_fields = ['email', 'first_name', 'last_name']
    readonly_fields = ['uuid', 'created', 'updated']
    ordering = ('-created',)

    actions = ['send_welcome_email', 'send_verification_email']

    def send_welcome_email(self, request, queryset):
        for subscriber in queryset:
            subscriber.send_welcome_email()

    send_welcome_email.short_description = _('Enviar email de bienvenida')

    def send_verification_email(self, request, queryset):
        for subscriber in queryset:
            subscriber.send_verification_email(request)

    send_verification_email.short_description = _('Enviar email de verificación')


admin.site.register(PyVESubscriberModel, PyVESubscriberModelAdmin)
