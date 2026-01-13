from django.forms import EmailInput, ModelForm, Select, TextInput, HiddenInput
from django.utils.translation import gettext_lazy as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel


class PyVESubscriberModelForm(ModelForm):
    class Meta:
        model = PyVESubscriberModel
        fields = ['first_name', 'last_name', 'email', 'country', 'source']
        widgets = {
            'first_name': TextInput(attrs={'class': 'form-control', 'placeholder': _('Nombre'), 'required': True}),
            'last_name': TextInput(attrs={'class': 'form-control', 'placeholder': _('Apellido'), 'required': True}),
            'email': EmailInput(
                attrs={'class': 'form-control', 'placeholder': _('Correo Electrónico'), 'required': True}
            ),
            'country': Select(attrs={'class': 'form-control', 'placeholder': _('País'), 'required': True}),
            'source': HiddenInput(attrs={'class': 'form-control', 'placeholder': _('Origen del suscriptor')}),
        }
        labels = {
            'first_name': _('Nombre'),
            'last_name': _('Apellido'),
            'email': _('Correo Electrónico'),
            'country': _('País'),
        }
