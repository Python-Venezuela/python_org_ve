"""Campo trampa, tope por IP, correos temporales y el barrido de spam ya guardado."""

from __future__ import annotations

import re
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.conf import settings
from django.contrib.messages import get_messages
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.forms import HiddenInput, TextInput
from django.http import HttpRequest, HttpResponse
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone, translation

from pyve_web.pyve_subscribers.client_ip import ClientIpResolver
from pyve_web.pyve_subscribers.disposable_emails import DisposableEmailChecker
from pyve_web.pyve_subscribers.forms import PyVESubscriberModelForm
from pyve_web.pyve_subscribers.models import PyVESubscriberModel
from pyve_web.pyve_subscribers.rate_limit import SIGNUP_RATE_LIMIT, SIGNUP_RATE_WINDOW_SECONDS
from pyve_web.pyve_subscribers.spam import DISPOSABLE_EMAIL_MESSAGE, RATE_LIMIT_MESSAGE, SpamProtectionFormMixin
from pyve_web.pyve_subscribers.spam_sweep import (
    IP_SIGNAL_SKIPPED,
    REASON_DISPOSABLE,
    REASON_IP_BURST,
    REASON_JUNK_NAME,
    SIGNUP_SPAM_IP_BURST,
    SPAM_FLAG_KEY,
    SpamFlagStore,
)


class ManualClock:
    """Reloj fijo. Las pruebas lo adelantan para vencer la hora del tope."""

    def __init__(self) -> None:
        """Empieza en un instante cualquiera, lejos del reloj de la máquina."""
        self.now = 1_700_000_000.0

    def time(self) -> float:
        """Devuelve el instante que la prueba dejó puesto."""
        return self.now

    def advance(self, seconds: float) -> None:
        """Corre el reloj hacia adelante."""
        self.now += seconds


class ClientIpTests(TestCase):
    """Fly-Client-IP manda. X-Forwarded-For no se lee."""

    def request_with(self, **meta: str) -> HttpRequest:
        """Arma una petición con los encabezados que diga la prueba."""
        request = RequestFactory().post(path='/subscribers/new/')
        request.META.update(meta)
        return request

    def test_fly_header_wins_over_a_spoofed_forwarded_for(self) -> None:
        """La IP de Fly se usa aunque el cliente haya inventado el primer X-Forwarded-For."""
        request = self.request_with(
            HTTP_FLY_CLIENT_IP='203.0.113.10',
            HTTP_X_FORWARDED_FOR='198.51.100.5, 203.0.113.10',
            REMOTE_ADDR='172.16.0.1',
        )
        self.assertEqual(ClientIpResolver().from_request(request), '203.0.113.10')

    def test_blank_fly_header_falls_back_to_remote_addr(self) -> None:
        """Sin IP de Fly, queda REMOTE_ADDR y el X-Forwarded-For sigue sin usarse."""
        request = self.request_with(
            HTTP_FLY_CLIENT_IP='   ',
            HTTP_X_FORWARDED_FOR='198.51.100.5',
            REMOTE_ADDR='10.0.0.8',
        )
        self.assertEqual(ClientIpResolver().from_request(request), '10.0.0.8')

    def test_missing_fly_header_ignores_forwarded_for(self) -> None:
        """Si Fly no manda el encabezado, no se toma el primer valor reenviado."""
        request = self.request_with(
            HTTP_X_FORWARDED_FOR='198.51.100.5, 10.0.0.8',
            REMOTE_ADDR='10.0.0.8',
        )
        resolved = ClientIpResolver().from_request(request)
        self.assertEqual(resolved, '10.0.0.8')
        self.assertNotEqual(resolved, '198.51.100.5')


class DisposableEmailTests(TestCase):
    """El dominio exacto y sus subdominios, sin importar mayúsculas."""

    def test_known_domains_subdomains_and_case(self) -> None:
        """Los servicios temporales coinciden. Un dominio parecido, no."""
        checker = DisposableEmailChecker()
        blocked = (
            'a@mailinator.com',
            'A@MAILINATOR.COM',
            'a@foo.mailinator.com',
            'a@a.b.mailinator.com',
            'a@temp-mail.org',
            'a@bar.tempmail.com',
            'a@10minutemail.com',
            'a@x.10minutemail.co.uk',
            'a@guerrillamail.com',
            'a@Guerrillamail.BIZ',
            'a@sub.grr.la',
            'a@sharklasers.com',
            'a@yopmail.com',
            'a@YOPMAIL.FR',
            'a@trashmail.com',
            'a@getnada.com',
            'a@dispostable.com',
            'a@maildrop.cc',
            'a@throwawaymail.com',
            'a@fakeinbox.com',
        )
        for email in blocked:
            with self.subTest(email=email):
                self.assertTrue(checker.is_disposable(email))

        allowed = (
            'ana@gmail.com',
            'ana@python.org.ve',
            'ana@notmailinator.com',
            'ana@mailinator.com.example.com',
            'ana@example.com',
        )
        for email in allowed:
            with self.subTest(email=email):
                self.assertFalse(checker.is_disposable(email))


class SignupSpamTests(TestCase):
    """El alta pública: trampa, tope, correo temporal y el HTML del formulario."""

    def setUp(self) -> None:
        """Español por defecto y la caché del tope vacía, para no heredar otro test."""
        translation.activate('es')
        self.addCleanup(translation.deactivate)
        cache.clear()

    def post_signup(self, email: str, honeypot: str = '', **meta: str) -> HttpResponse:
        """Manda un alta como el formulario, con la IP que pida la prueba."""
        data = {
            'first_name': 'Ana',
            'last_name': 'Rivas',
            'email': email,
            SpamProtectionFormMixin.HONEYPOT_FIELD_NAME: honeypot,
        }
        url = reverse('pyve_subscribers:subscribe-new')
        return self.client.post(path=url, data=data, **meta)

    def message_texts(self, response: HttpResponse) -> list[str]:
        """Textos que la vista dejó en la petición, sin seguir el redirect."""
        return [str(item.message) for item in get_messages(request=response.wsgi_request)]

    def test_empty_honeypot_still_saves(self) -> None:
        """Un alta con el campo trampa vacío se guarda y manda la verificación."""
        response = self.post_signup(email='ana@example.com', honeypot='')
        self.assertRedirects(response, '/', fetch_redirect_response=False)
        self.assertEqual(PyVESubscriberModel.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verifica tu correo electrónico', mail.outbox[0].subject)
        self.assertNotIn('Nuevo Suscriptor', mail.outbox[0].subject)

    def test_filled_honeypot_looks_like_success_and_saves_nothing(self) -> None:
        """Si el campo trampa viene lleno, el bot ve el aviso de éxito y no pasa nada más."""
        with self.assertLogs(logger='pyve_web.pyve_subscribers.spam', level='INFO') as captured:
            response = self.post_signup(email='bot@example.com', honeypot='https://spam.example')
        self.assertRedirects(response, '/', fetch_redirect_response=False)
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(
            '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
            self.message_texts(response),
        )
        self.assertTrue(any('silencio' in line for line in captured.output))

    def test_filled_honeypot_hides_an_invalid_email(self) -> None:
        """Aunque el correo no sirva, el campo trampa lleno no muestra el error del formulario."""
        response = self.post_signup(email='no-es-correo', honeypot='relleno')
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertNotIn('Hubo un error en el formulario. Por favor, revisa los datos.', self.message_texts(response))
        self.assertIn(
            '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
            self.message_texts(response),
        )

    def test_sixth_signup_is_blocked_until_the_window_passes(self) -> None:
        """Cinco altas entran. La sexta no. Pasada la hora, vuelve a entrar."""
        clock = ManualClock()
        with (
            patch('django.core.cache.backends.locmem.time.time', clock.time),
            patch('django.core.cache.backends.base.time.time', clock.time),
        ):
            for number in range(1, SIGNUP_RATE_LIMIT + 1):
                response = self.post_signup(email=f'persona{number}@example.com', REMOTE_ADDR='203.0.113.20')
                self.assertIn(
                    '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
                    self.message_texts(response),
                )
            self.assertEqual(PyVESubscriberModel.objects.count(), SIGNUP_RATE_LIMIT)

            blocked = self.post_signup(email='persona6@example.com', REMOTE_ADDR='203.0.113.20')
            self.assertEqual(PyVESubscriberModel.objects.count(), SIGNUP_RATE_LIMIT)
            self.assertIn(RATE_LIMIT_MESSAGE, self.message_texts(blocked))
            self.assertEqual(len(mail.outbox), SIGNUP_RATE_LIMIT)

            clock.advance(SIGNUP_RATE_WINDOW_SECONDS + 1)
            allowed = self.post_signup(email='persona7@example.com', REMOTE_ADDR='203.0.113.20')
            self.assertEqual(PyVESubscriberModel.objects.count(), SIGNUP_RATE_LIMIT + 1)
            self.assertIn(
                '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
                self.message_texts(allowed),
            )

    def test_another_ip_is_not_blocked_by_the_first(self) -> None:
        """El tope es por IP. Otra dirección sigue pudiendo apuntarse."""
        for number in range(1, SIGNUP_RATE_LIMIT + 1):
            self.post_signup(email=f'lleno{number}@example.com', REMOTE_ADDR='203.0.113.30')
        blocked = self.post_signup(email='de-mas@example.com', REMOTE_ADDR='203.0.113.30')
        other = self.post_signup(email='otra@example.com', REMOTE_ADDR='203.0.113.31')
        self.assertIn(RATE_LIMIT_MESSAGE, self.message_texts(blocked))
        self.assertEqual(
            self.message_texts(other)[-1],
            '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
        )
        self.assertTrue(PyVESubscriberModel.objects.filter(email='otra@example.com').exists())
        self.assertFalse(PyVESubscriberModel.objects.filter(email='de-mas@example.com').exists())

    def test_spoofed_forwarded_for_does_not_open_a_new_bucket(self) -> None:
        """Cambiar X-Forwarded-For no reinicia el tope si la IP de Fly es la misma."""
        meta = {
            'HTTP_FLY_CLIENT_IP': '203.0.113.40',
            'REMOTE_ADDR': '10.0.0.4',
        }
        for number in range(1, SIGNUP_RATE_LIMIT + 1):
            self.post_signup(
                email=f'fly{number}@example.com',
                HTTP_X_FORWARDED_FOR=f'198.51.100.{number}',
                **meta,
            )
        blocked = self.post_signup(
            email='fly-extra@example.com',
            HTTP_X_FORWARDED_FOR='203.0.113.99',
            **meta,
        )
        other_fly = self.post_signup(
            email='otra-fly@example.com',
            HTTP_FLY_CLIENT_IP='203.0.113.41',
            HTTP_X_FORWARDED_FOR='198.51.100.1',
            REMOTE_ADDR='10.0.0.4',
        )
        self.assertIn(RATE_LIMIT_MESSAGE, self.message_texts(blocked))
        self.assertEqual(
            self.message_texts(other_fly)[-1],
            '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
        )
        self.assertTrue(PyVESubscriberModel.objects.filter(email='otra-fly@example.com').exists())

    def test_english_rate_limit_message(self) -> None:
        """En inglés, el tope se dice con la traducción, no con el texto en español."""
        for number in range(1, SIGNUP_RATE_LIMIT + 1):
            self.client.post(
                path='/en/subscribers/new/',
                data={
                    'first_name': 'Ana',
                    'last_name': 'Rivas',
                    'email': f'en{number}@example.com',
                    'company_website': '',
                },
                REMOTE_ADDR='203.0.113.50',
            )
        blocked = self.client.post(
            path='/en/subscribers/new/',
            data={
                'first_name': 'Ana',
                'last_name': 'Rivas',
                'email': 'en-extra@example.com',
                'company_website': '',
            },
            REMOTE_ADDR='203.0.113.50',
        )
        texts = self.message_texts(blocked)
        self.assertIn(
            "You've tried several times from this connection. Wait an hour and sign up again.",
            texts,
        )
        self.assertNotIn(RATE_LIMIT_MESSAGE, texts)

    def test_disposable_email_is_rejected_on_the_form(self) -> None:
        """Un correo temporal, en cualquier mayúscula o subdominio, no se guarda."""
        samples = (
            'bot@Mailinator.com',
            'bot@Foo.Guerrillamail.com',
            'bot@maildrop.cc',
            'bot@sub.yopmail.com',
        )
        for email in samples:
            with self.subTest(email=email):
                cache.clear()
                response = self.post_signup(email=email)
                self.assertFalse(PyVESubscriberModel.objects.filter(email__iexact=email).exists())
                self.assertEqual(len(mail.outbox), 0)
                self.assertIn(DISPOSABLE_EMAIL_MESSAGE, self.message_texts(response))

    def test_english_disposable_message(self) -> None:
        """En inglés, el rechazo del correo temporal sale traducido."""
        response = self.client.post(
            path='/en/subscribers/new/',
            data={
                'first_name': 'Ana',
                'last_name': 'Rivas',
                'email': 'bot@temp-mail.org',
                'company_website': '',
            },
        )
        texts = self.message_texts(response)
        self.assertIn(
            "That email is temporary and we can't add it. Use a personal or work address.",
            texts,
        )
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)

    def test_form_widget_is_text_and_offscreen(self) -> None:
        """El widget no es hidden, y la plantilla lo envuelve en la clase que lo saca de la pantalla."""
        form = PyVESubscriberModelForm()
        field = form.fields[SpamProtectionFormMixin.HONEYPOT_FIELD_NAME]
        self.assertIsInstance(field.widget, TextInput)
        self.assertNotIsInstance(field.widget, HiddenInput)
        self.assertEqual(field.widget.attrs['class'], 'signup-offscreen')
        self.assertEqual(field.widget.attrs['autocomplete'], 'off')
        self.assertEqual(field.widget.attrs['tabindex'], '-1')
        self.assertEqual(field.widget.attrs['aria-hidden'], 'true')

        html = render_to_string(
            template_name='pyve_site/includes/signup_form.html',
            context={'subscriber_form': form, 'embedded': 'yes'},
            request=RequestFactory().get(path='/unirse/'),
        )
        match = re.search(r'<input[^>]*name="company_website"[^>]*>', html)
        self.assertIsNotNone(match)
        tag = match.group(0) if match else ''
        self.assertIn('type="text"', tag)
        self.assertNotIn('type="hidden"', tag)
        self.assertIn('class="signup-offscreen"', tag)
        self.assertIn('autocomplete="off"', tag)
        self.assertIn('tabindex="-1"', tag)
        self.assertIn('aria-hidden="true"', tag)
        self.assertIn('<div class="signup-offscreen" aria-hidden="true">', html)
        self.assertIn('left: -10000px', stylesheet_source())
        self.assertIn('.signup-offscreen', stylesheet_bundle())
        self.assertNotIn('display:none', offscreen_rule(stylesheet_source()))


class SpamSweepTests(TestCase):
    """El comando imprime, marca o borra. Por defecto no toca la base."""

    def setUp(self) -> None:
        """Español, por si el comando llegara a traducir, y la bandeja limpia después de crear."""
        translation.activate('es')
        self.addCleanup(translation.deactivate)

    def make_subscriber(self, email: str, **fields: object) -> PyVESubscriberModel:
        """Crea una ficha. La señal de alta manda correos a la bandeja de prueba, no a internet."""
        return PyVESubscriberModel.objects.create(
            first_name=fields.get('first_name', 'Ana'),
            last_name=fields.get('last_name', 'Rivas'),
            email=email,
            verified=fields.get('verified', False),
            active=fields.get('active', True),
            data=fields.get('data') or {},
        )

    def age(self, subscriber: PyVESubscriberModel, days: int) -> None:
        """Echa atrás la fecha de alta sin pasar por el save del modelo."""
        PyVESubscriberModel.objects.filter(pk=subscriber.pk).update(created=timezone.now() - timedelta(days=days))

    def run_sweep(self, *args: str, stdin: str = '') -> str:
        """Corre el comando contra la base de prueba y devuelve lo que imprimió."""
        output = StringIO()
        call_command(
            'sweep_spam_subscribers',
            *args,
            stdout=output,
            stdin=StringIO(stdin),
        )
        return output.getvalue()

    def test_dry_run_lists_matches_and_changes_nothing(self) -> None:
        """Sin flags, el reporte nombra el spam y deja las fichas como estaban."""
        spam = self.make_subscriber(email='bot@mailinator.com')
        self.make_subscriber(email='nueva@example.com')
        stale = self.make_subscriber(email='vieja@example.com')
        self.age(stale, days=20)
        self.make_subscriber(email='enlace@example.com', first_name='Mira https://spam.example', verified=True)
        fine = self.make_subscriber(email='ana@example.com', verified=True)
        young = self.make_subscriber(email='ayer@example.com')
        self.age(young, days=2)

        text = self.run_sweep()
        self.assertIn('Simulación. No se cambió nada.', text)
        self.assertIn(IP_SIGNAL_SKIPPED, text)
        self.assertIn('bot@mailinator.com', text)
        self.assertIn(REASON_DISPOSABLE, text)
        self.assertIn('vieja@example.com', text)
        self.assertIn('sin confirmar desde hace al menos 14 días', text)
        self.assertIn('enlace@example.com', text)
        self.assertIn(REASON_JUNK_NAME, text)
        self.assertNotIn('ana@example.com', text)
        self.assertNotIn('ayer@example.com', text)
        self.assertNotIn('nueva@example.com', text)

        spam.refresh_from_db()
        self.assertFalse((spam.data or {}).get(SPAM_FLAG_KEY))
        self.assertTrue(PyVESubscriberModel.objects.filter(pk=fine.pk).exists())
        self.assertEqual(PyVESubscriberModel.objects.count(), 6)

    def test_ip_burst_matches_only_when_an_ip_is_stored(self) -> None:
        """Si data trae la IP y hay muchas fichas, entran. Si no hay IP, el reporte lo dice."""
        shared = '203.0.113.77'
        for number in range(SIGNUP_SPAM_IP_BURST):
            self.make_subscriber(
                email=f'rafaga{number}@example.com',
                verified=True,
                data={'client_ip': shared},
            )
        self.make_subscriber(
            email='sola@example.com',
            verified=True,
            data={'client_ip': '203.0.113.78'},
        )
        text = self.run_sweep()
        self.assertNotIn(IP_SIGNAL_SKIPPED, text)
        self.assertIn(REASON_IP_BURST, text)
        self.assertIn('rafaga0@example.com', text)
        self.assertNotIn('sola@example.com', text)

    def test_younger_than_the_window_is_not_stale_until_the_option_says_so(self) -> None:
        """Con 14 días no entra un alta de 10. Con --older-than-days 7, sí."""
        subscriber = self.make_subscriber(email='diez@example.com')
        self.age(subscriber, days=10)
        quiet = self.run_sweep()
        self.assertNotIn('diez@example.com', quiet)
        listed = self.run_sweep('--older-than-days', '7')
        self.assertIn('diez@example.com', listed)
        self.assertIn('sin confirmar desde hace al menos 7 días', listed)

    def test_flag_marks_data_without_a_new_column(self) -> None:
        """--flag escribe spam_flag en data y no toca active ni verified."""
        subscriber = self.make_subscriber(email='bot@yopmail.com', verified=False, active=True)
        text = self.run_sweep('--flag')
        self.assertIn('Marcados: 1.', text)
        subscriber.refresh_from_db()
        self.assertIsInstance(subscriber.data, dict)
        self.assertTrue(subscriber.data[SPAM_FLAG_KEY])
        self.assertIn(REASON_DISPOSABLE, subscriber.data['spam_reasons'])
        self.assertTrue(subscriber.active)
        self.assertFalse(subscriber.verified)
        self.assertTrue(SpamFlagStore().can_flag())

    def test_flag_says_so_when_no_field_fits(self) -> None:
        """Si no hubiera dónde marcar, el comando lo dice y no escribe."""
        subscriber = self.make_subscriber(email='bot@trashmail.com')
        with patch('pyve_web.pyve_subscribers.spam_sweep.SpamFlagStore.can_flag', return_value=False):
            text = self.run_sweep('--flag')
        self.assertIn('no voy a crear una migración', text)
        subscriber.refresh_from_db()
        self.assertFalse((subscriber.data or {}).get(SPAM_FLAG_KEY))

    def test_purge_requires_yes_or_confirmation(self) -> None:
        """Sin un sí no borra. Con --yes o con si, borra solo lo del reporte."""
        spam = self.make_subscriber(email='bot@dispostable.com')
        fine = self.make_subscriber(email='ana@example.com', verified=True)

        refused = self.run_sweep('--purge', stdin='no\n')
        self.assertIn('No se borró nada.', refused)
        self.assertTrue(PyVESubscriberModel.objects.filter(pk=spam.pk).exists())

        confirmed = self.run_sweep('--purge', stdin='si\n')
        self.assertIn('Borrados: 1.', confirmed)
        self.assertFalse(PyVESubscriberModel.objects.filter(email='bot@dispostable.com').exists())
        self.assertTrue(PyVESubscriberModel.objects.filter(pk=fine.pk).exists())

    def test_purge_yes_deletes_without_a_prompt_answer(self) -> None:
        """--yes borra aunque nadie escriba en la terminal."""
        self.make_subscriber(email='bot@fakeinbox.com')
        fine = self.make_subscriber(email='queda@example.com', verified=True)
        text = self.run_sweep('--purge', '--yes', stdin='')
        self.assertIn('Borrados: 1.', text)
        self.assertNotIn('Escribe si', text)
        self.assertFalse(PyVESubscriberModel.objects.filter(email='bot@fakeinbox.com').exists())
        self.assertTrue(PyVESubscriberModel.objects.filter(pk=fine.pk).exists())

    def test_flag_and_purge_together_change_nothing(self) -> None:
        """Las dos acciones a la vez se rechazan antes de tocar la base."""
        subscriber = self.make_subscriber(email='bot@getnada.com')
        with self.assertRaises(CommandError):
            self.run_sweep('--flag', '--purge', '--yes')
        self.assertTrue(PyVESubscriberModel.objects.filter(pk=subscriber.pk).exists())
        subscriber.refresh_from_db()
        self.assertFalse((subscriber.data or {}).get(SPAM_FLAG_KEY))


def stylesheet_source() -> str:
    """CSS de origen, el que se edita a mano."""
    path = settings.BASE_DIR / 'pyve_styles' / 'src' / 'main.css'
    return path.read_text(encoding='utf-8')


def stylesheet_bundle() -> str:
    """CSS que Django sirve. Tiene que traer la misma clase."""
    path = settings.BASE_DIR / 'pyve_web' / 'static' / 'pyve_web' / 'bundle' / 'assets' / 'pyve.css'
    return path.read_text(encoding='utf-8')


def offscreen_rule(css: str) -> str:
    """El bloque .signup-offscreen del CSS de origen, para ver que no usa display:none."""
    start = css.find('.signup-offscreen')
    if start < 0:
        return ''
    end = css.find('}', start)
    return css[start : end + 1]
