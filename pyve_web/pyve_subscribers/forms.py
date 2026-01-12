from django.forms import EmailInput, ModelForm, TextInput
from django.utils.translation import gettext_lazy as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel


class PyVESubscriberModelForm(ModelForm):
    class Meta:
        model = PyVESubscriberModel
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': TextInput(attrs={'class': 'form-control', 'placeholder': _('Nombre'), 'required': True}),
            'last_name': TextInput(attrs={'class': 'form-control', 'placeholder': _('Apellido'), 'required': True}),
            'email': EmailInput(attrs={'class': 'form-control', 'placeholder': _('Correo Electrónico'), 'required': True}),
        }
        labels = {
            'first_name': _('Nombre'),
            'last_name': _('Apellido'),
            'email': _('Correo Electrónico'),
        }
