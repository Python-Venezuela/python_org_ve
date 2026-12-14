"""Orden del país en el formulario de la lista.

Unos códigos van primero. El resto se ordena por el nombre visible,
sin acentos, y el valor que se guarda sigue siendo el código.
"""

from __future__ import annotations

import re

from django.core.cache import cache
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import translation

from pyve_web.pyve_subscribers.forms import (
    COUNTRY_LIST_BREAK,
    PINNED_COUNTRIES,
    CountryChoiceOrder,
    PyVESubscriberModelForm,
)
from pyve_web.pyve_subscribers.models import PyVESubscriberModel


class CountryOrderTests(TestCase):
    """El desplegable fija ocho países y deja el resto en orden, sin repetir."""

    def setUp(self) -> None:
        """Español por defecto y el tope de envíos en cero, para no heredar otra prueba."""
        translation.activate('es')
        self.addCleanup(translation.deactivate)
        cache.clear()

    def widget_choices(self, language: str) -> list[tuple[str, str]]:
        """Opciones que pinta el desplegable en ese idioma, raya incluida."""
        with translation.override(language):
            form = PyVESubscriberModelForm()
        return [(str(code), str(label)) for code, label in form.fields['country'].widget.choices]

    def country_codes(self, choices: list[tuple[str, str]]) -> list[str]:
        """Códigos de país, sin el blanco ni la raya."""
        return [code for code, _label in choices if code not in ('', COUNTRY_LIST_BREAK)]

    def test_pinned_countries_lead_in_both_languages(self) -> None:
        """El orden de arriba es el pedido, con el nombre del idioma activo."""
        for language, united_states, spain in (
            ('es', 'Estados Unidos', 'España'),
            ('en', 'United States of America', 'Spain'),
        ):
            with self.subTest(language=language):
                choices = self.widget_choices(language)
                codes = self.country_codes(choices)
                labels = dict(choices)
                self.assertEqual(tuple(codes[: len(PINNED_COUNTRIES)]), PINNED_COUNTRIES)
                self.assertEqual(codes[6], 'AR')
                self.assertEqual(codes[7], 'PA')
                self.assertEqual(labels['US'], united_states)
                self.assertEqual(labels['ES'], spain)
                self.assertEqual(labels['EC'], 'Ecuador')
                self.assertEqual(choices[0][0], '')

    def test_the_rest_is_alphabetical_and_not_repeated(self) -> None:
        """Debajo no se repiten los fijados, y el nombre visible va en orden sin acentos."""
        order = CountryChoiceOrder()
        self.assertLess(order.sort_key('Ecuador'), order.sort_key('España'))
        self.assertLess(order.sort_key('España'), order.sort_key('Zambia'))
        self.assertLess(order.sort_key('Åland Islands'), order.sort_key('Zimbabwe'))

        for language in ('es', 'en'):
            with self.subTest(language=language):
                choices = self.widget_choices(language)
                codes = self.country_codes(choices)
                self.assertEqual(len(codes), len(set(codes)))
                tail = codes[len(PINNED_COUNTRIES) :]
                for code in PINNED_COUNTRIES:
                    self.assertNotIn(code, tail)
                self.assertNotIn('AR', tail)
                self.assertNotIn('PA', tail)
                rest = [
                    label
                    for code, label in choices
                    if code not in PINNED_COUNTRIES and code not in ('', COUNTRY_LIST_BREAK)
                ]
                keys = [order.sort_key(label) for label in rest]
                self.assertEqual(keys, sorted(keys))
                positions = {code: index for index, code in enumerate(codes)}
                self.assertLess(positions['AX'], positions['ZW'])

    def test_the_separator_is_shown_and_is_not_a_valid_country(self) -> None:
        """La raya separa los grupos y el formulario no la acepta como país."""
        choices = self.widget_choices('es')
        codes = [code for code, _label in choices]
        self.assertEqual(codes[len(PINNED_COUNTRIES) + 1], COUNTRY_LIST_BREAK)
        form = PyVESubscriberModelForm(
            data={
                'first_name': 'Ana',
                'last_name': 'Rivas',
                'email': 'ana@example.com',
                'country': COUNTRY_LIST_BREAK,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn('country', form.errors)
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)

    def test_rendered_dropdown_keeps_the_pinned_order(self) -> None:
        """La plantilla solo pinta las opciones que armó el formulario."""
        with translation.override('es'):
            html = render_to_string(
                template_name='pyve_site/includes/signup_form.html',
                context={'subscriber_form': PyVESubscriberModelForm(), 'embedded': 'yes'},
                request=RequestFactory().get(path='/unirse/'),
            )
        positions = [html.index(f'value="{code}"') for code in PINNED_COUNTRIES]
        self.assertEqual(positions, sorted(positions))
        break_tag = re.search(r'<option[^>]*value="country-break"[^>]*>', html)
        self.assertIsNotNone(break_tag)
        self.assertIn('disabled', break_tag.group(0) if break_tag else '')

    def test_a_submitted_country_code_still_validates(self) -> None:
        """Argentina y Panamá, ya arriba, y Venezuela, que quedó abajo, se guardan igual."""
        url = reverse('pyve_subscribers:subscribe-new')
        for email, code in (
            ('ana-ar@example.com', 'AR'),
            ('ana-pa@example.com', 'PA'),
            ('ana-ve@example.com', 'VE'),
        ):
            with self.subTest(code=code):
                response = self.client.post(
                    path=url,
                    data={
                        'first_name': 'Ana',
                        'last_name': 'Rivas',
                        'email': email,
                        'country': code,
                        'company_website': '',
                    },
                )
                self.assertRedirects(response, '/', fetch_redirect_response=False)
                subscriber = PyVESubscriberModel.objects.get(email=email)
                self.assertEqual(str(subscriber.country), code)
