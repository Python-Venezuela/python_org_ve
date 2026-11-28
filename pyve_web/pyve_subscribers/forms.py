"""Signup form for the Python Venezuela community list.

The form asks for a name, an email, and a country. The page that rendered it
is stored in a hidden source field.
"""

from django.forms import EmailInput, HiddenInput, ModelForm, Select, TextInput
from django.utils.translation import gettext_lazy as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel


class PyVESubscriberModelForm(ModelForm):
    """Collects a name, an email, and a country for the community list."""

    CONTROL_CLASS = 'field-control'

    class Meta:
        """Model fields shown on the public signup form."""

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
        """Builds the model fields, then applies the shared control style."""
        super().__init__(*args, **kwargs)
        self.present_fields()

    def present_fields(self) -> None:
        """Adds the design-system class to every visible control."""
        for field in self.fields.values():
            if isinstance(field.widget, HiddenInput):
                continue
            field.widget.attrs['class'] = self.CONTROL_CLASS
