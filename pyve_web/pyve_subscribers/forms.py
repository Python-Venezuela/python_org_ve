"""Formulario para sumarse a la lista de Python Venezuela.

Pide nombre, correo y país. La página que lo pintó queda en un campo oculto de origen.
"""

from django.forms import EmailInput, HiddenInput, ModelForm, Select, TextInput
from django.utils.translation import gettext_lazy as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel


class PyVESubscriberModelForm(ModelForm):
    """Junta nombre, correo y país para la lista de la comunidad."""

    # field-control carries the layout. The token classes paint the input.
    CONTROL_CLASS = 'field-control bg-background text-foreground border-control'

    class Meta:
        """Campos del modelo que se ven en el formulario público."""

        model = PyVESubscriberModel
        fields = ['first_name', 'last_name', 'email', 'country', 'source']
        widgets = {
            'first_name': TextInput(
                attrs={'placeholder': _('Nombre'), 'required': True, 'autocomplete': 'given-name'}
            ),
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

    def __init__(self, *args, **kwargs) -> None:
        """Arma los campos del modelo y les pone el estilo compartido."""
        super().__init__(*args, **kwargs)
        self.present_fields()

    def present_fields(self) -> None:
        """Le pone la clase del sistema visual a cada control visible."""
        for field in self.fields.values():
            if isinstance(field.widget, HiddenInput):
                continue
            field.widget.attrs['class'] = self.CONTROL_CLASS
