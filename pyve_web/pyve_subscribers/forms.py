"""Formulario para sumarse a la lista de Python Venezuela.

Pide nombre, correo y país. La página que lo pintó queda en un campo oculto de origen.
Unos países van primero en el desplegable. El resto sigue en orden alfabético
del nombre que se ve, y lo que se guarda sigue siendo el código del país.
"""

import unicodedata
from collections.abc import Iterable

from django.forms import EmailInput, HiddenInput, ModelForm, Select, TextInput
from django.utils.encoding import force_str
from django.utils.translation import gettext_lazy as _

from pyve_web.pyve_subscribers.models import PyVESubscriberModel
from pyve_web.pyve_subscribers.spam import SpamProtectionFormMixin

# Estados Unidos, Colombia, España, Chile, Perú, Ecuador, Argentina y Panamá.
# El resto va debajo, sin repetirlos.
PINNED_COUNTRIES: tuple[str, ...] = ('US', 'CO', 'ES', 'CL', 'PE', 'EC', 'AR', 'PA')
COUNTRY_LIST_BREAK = 'country-break'
COUNTRY_LIST_BREAK_LABEL = '────────'


class CountrySelect(Select):
    """Desplegable de países. La raya entre los dos grupos no se puede elegir."""

    def create_option(
        self,
        name: str,
        value: object,
        label: object,
        selected: bool,
        index: int,
        subindex: int | None = None,
        attrs: dict[str, object] | None = None,
    ) -> dict[str, object]:
        """Marca la raya como deshabilitada para que el navegador no la mande."""
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )
        if str(value) == COUNTRY_LIST_BREAK:
            option['attrs']['disabled'] = True
        return option


class CountryChoiceOrder:
    """Arma las opciones del país: unos códigos arriba y el resto por el nombre visible."""

    def sort_key(self, name: str) -> str:
        """Clave sin acentos ni mayúsculas, para que España quede entre las E y no al final."""
        decomposed = unicodedata.normalize('NFKD', name)
        plain = ''.join(char for char in decomposed if not unicodedata.combining(char))
        return plain.casefold()

    def build(self, choices: Iterable[tuple[object, object]]) -> list[tuple[str, str]]:
        """Deja el blanco, los países fijados, una raya, y el resto sin repetir códigos.

        La raya no es un país. El formulario no la acepta como valor.
        """
        blank: list[tuple[str, str]] = []
        by_code: dict[str, str] = {}
        for code, label in choices:
            code_text = force_str(code)
            label_text = force_str(label)
            if code_text == '':
                blank.append(('', label_text))
                continue
            by_code[code_text] = label_text

        pinned: list[tuple[str, str]] = []
        for code in PINNED_COUNTRIES:
            name = by_code.pop(code, None)
            if name is None:
                continue
            pinned.append((code, name))

        rest = sorted(by_code.items(), key=lambda item: self.sort_key(item[1]))
        ordered = blank + pinned
        if pinned and rest:
            ordered.append((COUNTRY_LIST_BREAK, COUNTRY_LIST_BREAK_LABEL))
        ordered.extend(rest)
        return ordered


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
            'country': CountrySelect(attrs={'autocomplete': 'country'}),
            'source': HiddenInput(),
        }
        labels = {
            'first_name': _('Nombre'),
            'last_name': _('Apellido'),
            'email': _('Correo Electrónico'),
            'country': _('País'),
        }

    def __init__(self, *args: object, client_ip: str = '', **kwargs: object) -> None:
        """Arma los campos del modelo, el orden de los países y el estilo compartido."""
        super().__init__(*args, client_ip=client_ip, **kwargs)
        self.order_countries()
        self.present_fields()

    def order_countries(self) -> None:
        """Pone los países fijados arriba. Los códigos que se guardan siguen iguales.

        La raya se pinta en el desplegable y no entra en las opciones válidas,
        así un envío de ese valor no pasa la validación.
        """
        field = self.fields.get('country')
        if field is None:
            return
        display = CountryChoiceOrder().build(choices=field.choices)
        field.choices = [item for item in display if item[0] != COUNTRY_LIST_BREAK]
        field.widget.choices = display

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
