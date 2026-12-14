"""Formulario para sumarse a la lista de Python Venezuela.

Pide nombre, correo y país. La página que lo pintó queda en un campo oculto de origen.
"""

from django.forms import EmailInput, HiddenInput, ModelForm, Select, TextInput
from django.utils.translation import gettext_lazy as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel
from pyve_web.pyve_subscribers.spam import SpamProtectionFormMixin


class PyVESubscriberModelForm(SpamProtectionFormMixin, ModelForm):
    """Junta nombre, correo y país para la lista de la comunidad."""

    # field-control carries the layout. The token classes paint the input.
    CONTROL_CLASS = 'field-control bg-background text-foreground border-control'

    class Meta:
        """Campos del modelo que se ven en el formulario público."""

        model = PyVESubscriberModel
        fields = ['first_name', 'last_name', 'email', 'country', 'source']
        widgets = {
            'first_name': TextInput(attrs={'placeholder': _('Nombre'), 'required': True, 'autocomplete': 'given-name'}),
            'last_name': TextInput(
                attrs={'placeholder': _('Apellido'), 'required': True, 'autocomplete': 'family-name'}
            ),
            'email': EmailInput(
                attrs={'placeholder': _('Correo Electrónico'), 'required': True, 'autocomplete': 'email'}
            ),
            'country': Select(attrs={'autocomplete': 'country'}),
            'source': HiddenInput(),
        }
        labels = {
            'first_name': _('Nombre'),
            'last_name': _('Apellido'),
            'email': _('Correo Electrónico'),
            'country': _('País'),
        }

    def __init__(self, *args: object, client_ip: str = '', **kwargs: object) -> None:
        """Arma los campos del modelo, el campo trampa y el estilo compartido."""
        super().__init__(*args, client_ip=client_ip, **kwargs)
        self.present_fields()

    def present_fields(self) -> None:
        """Le pone la clase del sistema visual a cada control visible.

        El campo trampa no entra: su clase lo deja fuera de la pantalla.
        """
        for name, field in self.fields.items():
            if name == self.HONEYPOT_FIELD_NAME:
                continue
            if isinstance(field.widget, HiddenInput):
                continue
            field.widget.attrs['class'] = self.CONTROL_CLASS
