"""Cloudflare Turnstile on the public signup form.

The siteverify call is mocked. A valid token may save a subscriber.
A missing token, an invalid token, and a network error save nothing.
"""

from __future__ import annotations

import re
import urllib.error
import urllib.parse
import urllib.request
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

from django.contrib.messages import get_messages
from django.core import mail
from django.core.cache import cache
from django.http import HttpResponse
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import translation
from wagtail.models import Page, Site

from pyve_cicd.flyio import FlyIODeployments
from pyve_web.pyve_site.models import PyVEHomePageModel
from pyve_web.pyve_subscribers.models import PyVESubscriberModel
from pyve_web.pyve_subscribers.rate_limit import SIGNUP_RATE_LIMIT
from pyve_web.pyve_subscribers.spam import DISPOSABLE_EMAIL_MESSAGE, SpamProtectionFormMixin
from pyve_web.pyve_subscribers.turnstile import (
    TURNSTILE_REJECTION_MESSAGE,
    TURNSTILE_SITEVERIFY_URL,
    TURNSTILE_TIMEOUT_SECONDS,
    TURNSTILE_TOKEN_FIELD,
)

join_list_migration = import_module(name='pyve_web.pyve_site.migrations.0013_join_list_page')

SITE_KEY = 'site-key-public'
SECRET_KEY = 'secret-key-private'
ENGLISH_REJECTION = "We couldn't confirm you're a person. Reload the page and try signing up again."


class SiteverifyResponse:
    """The body urlopen would hand back. The verifier uses it as a context manager."""

    def __init__(self, body: bytes) -> None:
        """Keeps the raw bytes Cloudflare would have sent."""
        self.body = body

    def read(self) -> bytes:
        """Returns the body once, the same way urlopen's response does."""
        return self.body

    def __enter__(self) -> SiteverifyResponse:
        """Enters the with-block the verifier wraps around urlopen."""
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        """Closes nothing. The fake response holds no socket."""
        return None


class TurnstileSecretWiringTests(SimpleTestCase):
    """The deploy copies the Turnstile keys the same way as the other CICD secrets."""

    def test_both_fly_apps_require_the_github_secret_names(self) -> None:
        """Dev and prod import CICD_TURNSTILE_SITE_KEY and CICD_TURNSTILE_SECRET_KEY."""
        deployments = FlyIODeployments()
        for app in (deployments.development, deployments.production):
            self.assertIn('CICD_TURNSTILE_SITE_KEY', app.secrets)
            self.assertIn('CICD_TURNSTILE_SECRET_KEY', app.secrets)

    def test_the_deploy_workflow_passes_those_github_secrets(self) -> None:
        """The Actions job maps the GitHub secrets into the env the import reads."""
        workflow = (Path(__file__).resolve().parents[3] / '.github' / 'workflows' / 'fly-deploy.yml').read_text(
            encoding='utf-8'
        )
        self.assertIn(
            'CICD_TURNSTILE_SITE_KEY: ${{ secrets.CICD_TURNSTILE_SITE_KEY || vars.CICD_TURNSTILE_SITE_KEY }}',
            workflow,
        )
        self.assertIn(
            'CICD_TURNSTILE_SECRET_KEY: ${{ secrets.CICD_TURNSTILE_SECRET_KEY || vars.CICD_TURNSTILE_SECRET_KEY }}',
            workflow,
        )


class TurnstileSignupCase(TestCase):
    """Shared POST helper. Spanish is the language the public form uses."""

    def setUp(self) -> None:
        """Spanish messages, and an empty rate-limit cache so tests do not share a window."""
        translation.activate('es')
        self.addCleanup(translation.deactivate)
        cache.clear()

    def post_signup(
        self,
        email: str = 'ana@example.com',
        token: str | None = 'token-ok',
        honeypot: str = '',
        first_name: str = 'Ana',
        path: str | None = None,
        **meta: str,
    ) -> HttpResponse:
        """Posts the public form. Omit the token with token=None."""
        data = {
            'first_name': first_name,
            'last_name': 'Rivas',
            'email': email,
            SpamProtectionFormMixin.HONEYPOT_FIELD_NAME: honeypot,
        }
        if token is not None:
            data[TURNSTILE_TOKEN_FIELD] = token
        url = path or reverse('pyve_subscribers:subscribe-new')
        return self.client.post(path=url, data=data, **meta)

    def message_texts(self, response: HttpResponse) -> list[str]:
        """Texts the view stored on this request, without following the redirect."""
        return [str(item.message) for item in get_messages(request=response.wsgi_request)]

    def posted_fields(self, request: urllib.request.Request) -> dict[str, str]:
        """Decodes the form body the verifier posted to siteverify."""
        raw = request.data
        if not isinstance(raw, bytes):
            raw = b''
        parsed = urllib.parse.parse_qs(raw.decode('utf-8'))
        return {key: values[-1] for key, values in parsed.items()}


@override_settings(CICD_TURNSTILE_SITE_KEY=SITE_KEY, CICD_TURNSTILE_SECRET_KEY=SECRET_KEY, IS_PROD=False)
class TurnstileVerificationTests(TurnstileSignupCase):
    """With both keys set, the view asks Cloudflare before it writes anyone."""

    def siteverify(self, body: bytes = b'{"success": true}', error: BaseException | None = None):
        """Patches urlopen. The returned dict collects the request and the timeout."""
        captured: dict[str, object] = {}

        def fake_urlopen(request: urllib.request.Request, timeout: float) -> SiteverifyResponse:
            """Records the call, then returns the body or raises the error under test."""
            captured['request'] = request
            captured['timeout'] = timeout
            if error is not None:
                raise error
            return SiteverifyResponse(body=body)

        return captured, fake_urlopen

    def test_valid_token_saves_and_sends_the_fly_ip(self) -> None:
        """A success from siteverify creates the subscriber and uses Fly-Client-IP."""
        captured, fake_urlopen = self.siteverify()
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen', side_effect=fake_urlopen):
            response = self.post_signup(token='token-valido', HTTP_FLY_CLIENT_IP='203.0.113.77', REMOTE_ADDR='10.0.0.8')
        self.assertRedirects(response, '/', fetch_redirect_response=False)
        self.assertEqual(PyVESubscriberModel.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verifica tu correo electrónico', mail.outbox[0].subject)
        self.assertNotIn('Nuevo Suscriptor', mail.outbox[0].subject)
        request = captured['request']
        self.assertIsInstance(request, urllib.request.Request)
        assert isinstance(request, urllib.request.Request)
        self.assertEqual(request.full_url, TURNSTILE_SITEVERIFY_URL)
        self.assertEqual(captured['timeout'], TURNSTILE_TIMEOUT_SECONDS)
        fields = self.posted_fields(request)
        self.assertEqual(fields['secret'], SECRET_KEY)
        self.assertEqual(fields['response'], 'token-valido')
        self.assertEqual(fields['remoteip'], '203.0.113.77')
        self.assertNotEqual(fields['remoteip'], '10.0.0.8')

    def test_invalid_token_saves_nothing(self) -> None:
        """success=false rejects the signup and leaves the table empty."""
        body = b'{"success": false, "error-codes": ["invalid-input-response"]}'
        captured, fake_urlopen = self.siteverify(body=body)
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen', side_effect=fake_urlopen):
            response = self.post_signup(token='token-malo')
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(TURNSTILE_REJECTION_MESSAGE, self.message_texts(response))
        self.assertIn('request', captured)

    def test_missing_token_saves_nothing_and_does_not_call_siteverify(self) -> None:
        """No token is a rejection. Cloudflare is not asked."""
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen') as urlopen:
            response = self.post_signup(token=None)
        urlopen.assert_not_called()
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(TURNSTILE_REJECTION_MESSAGE, self.message_texts(response))

    def test_network_error_saves_nothing(self) -> None:
        """A timeout or a failed connection rejects the signup and writes nothing."""
        errors = (
            urllib.error.URLError('timed out'),
            TimeoutError('timed out'),
        )
        for error in errors:
            with self.subTest(error=type(error).__name__):
                cache.clear()
                mail.outbox = []
                PyVESubscriberModel.objects.all().delete()
                captured, fake_urlopen = self.siteverify(error=error)
                with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen', side_effect=fake_urlopen):
                    response = self.post_signup(token='token-red', email='red@example.com')
                self.assertEqual(captured['timeout'], TURNSTILE_TIMEOUT_SECONDS)
                self.assertEqual(PyVESubscriberModel.objects.count(), 0)
                self.assertEqual(len(mail.outbox), 0)
                self.assertIn(TURNSTILE_REJECTION_MESSAGE, self.message_texts(response))

    def test_invalid_token_does_not_update_an_existing_subscriber(self) -> None:
        """A bad token must not take the update path either."""
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana@example.com',
        )
        mail.outbox = []
        body = b'{"success": false, "error-codes": ["invalid-input-response"]}'
        captured, fake_urlopen = self.siteverify(body=body)
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen', side_effect=fake_urlopen):
            response = self.post_signup(token='token-malo', first_name='Otra')
        subscriber.refresh_from_db()
        self.assertIn('request', captured)
        self.assertEqual(subscriber.first_name, 'Ana')
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(TURNSTILE_REJECTION_MESSAGE, self.message_texts(response))

    def test_english_rejection_uses_the_catalog(self) -> None:
        """The English page says the same thing in English."""
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen') as urlopen:
            response = self.post_signup(token=None, path='/en/subscribers/new/')
        urlopen.assert_not_called()
        self.assertIn(ENGLISH_REJECTION, self.message_texts(response))
        self.assertNotIn(TURNSTILE_REJECTION_MESSAGE, self.message_texts(response))

    def test_honeypot_still_saves_nothing_without_calling_siteverify(self) -> None:
        """A filled honeypot still looks like success and never asks Cloudflare."""
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen') as urlopen:
            response = self.post_signup(honeypot='https://spam.example', email='bot@example.com')
        urlopen.assert_not_called()
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(
            '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
            self.message_texts(response),
        )

    def test_disposable_email_is_still_rejected_when_the_token_is_valid(self) -> None:
        """Turnstile does not replace the disposable-domain check."""
        captured, fake_urlopen = self.siteverify()
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen', side_effect=fake_urlopen):
            response = self.post_signup(email='bot@mailinator.com')
        self.assertIn('request', captured)
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertIn(DISPOSABLE_EMAIL_MESSAGE, self.message_texts(response))

    def test_rate_limit_still_blocks_a_valid_token(self) -> None:
        """Five accepted signups still fill the hour. The sixth does not save."""
        captured, fake_urlopen = self.siteverify()
        with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen', side_effect=fake_urlopen):
            for number in range(1, SIGNUP_RATE_LIMIT + 1):
                self.post_signup(email=f'persona{number}@example.com', REMOTE_ADDR='203.0.113.90')
            blocked = self.post_signup(email='de-mas@example.com', REMOTE_ADDR='203.0.113.90')
        self.assertIn('request', captured)
        self.assertEqual(PyVESubscriberModel.objects.count(), SIGNUP_RATE_LIMIT)
        self.assertFalse(PyVESubscriberModel.objects.filter(email='de-mas@example.com').exists())
        self.assertIn(
            'Ya intentaste varias veces desde esta conexión. Espera una hora y vuelve a apuntarte.',
            self.message_texts(blocked),
        )


class TurnstileSkipPolicyTests(TurnstileSignupCase):
    """Production never skips. Dev skips only when both keys are empty."""

    def test_dev_without_keys_skips_warns_and_saves(self) -> None:
        """Unset keys in dev log a warning and still accept the signup."""
        with override_settings(CICD_TURNSTILE_SITE_KEY='', CICD_TURNSTILE_SECRET_KEY='', IS_PROD=False):
            with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen') as urlopen:
                with self.assertLogs(logger='pyve_web.pyve_subscribers.turnstile', level='WARNING') as captured:
                    response = self.post_signup(token=None)
        urlopen.assert_not_called()
        self.assertRedirects(response, '/', fetch_redirect_response=False)
        self.assertEqual(PyVESubscriberModel.objects.count(), 1)
        self.assertTrue(any('omitida' in line for line in captured.output))

    def test_production_without_keys_rejects_and_saves_nothing(self) -> None:
        """Production with empty keys does not call siteverify and does not save."""
        with override_settings(CICD_TURNSTILE_SITE_KEY='', CICD_TURNSTILE_SECRET_KEY='', IS_PROD=True):
            with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen') as urlopen:
                with self.assertLogs(logger='pyve_web.pyve_subscribers.turnstile', level='ERROR') as captured:
                    response = self.post_signup(token='token-que-no-se-usa')
        urlopen.assert_not_called()
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(TURNSTILE_REJECTION_MESSAGE, self.message_texts(response))
        self.assertTrue(any('no se puede omitir' in line for line in captured.output))

    def test_dev_with_only_one_key_does_not_skip(self) -> None:
        """A site key without the secret is a broken setup, so the signup is rejected."""
        with override_settings(CICD_TURNSTILE_SITE_KEY=SITE_KEY, CICD_TURNSTILE_SECRET_KEY='', IS_PROD=False):
            with patch('pyve_web.pyve_subscribers.turnstile.urllib.request.urlopen') as urlopen:
                response = self.post_signup(token='token-ok')
        urlopen.assert_not_called()
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertIn(TURNSTILE_REJECTION_MESSAGE, self.message_texts(response))


@override_settings(CICD_TURNSTILE_SITE_KEY=SITE_KEY, CICD_TURNSTILE_SECRET_KEY=SECRET_KEY, IS_PROD=False)
class TurnstileWidgetTests(TestCase):
    """The managed widget is on every page that renders the signup form."""

    def setUp(self) -> None:
        """Publishes the home page and /unirse/ on localhost."""
        root = Page.objects.get(id=1)
        self.home = root.add_child(instance=PyVEHomePageModel(title='Home', slug='home-page'))
        Site.objects.all().delete()
        Site.objects.create(hostname='localhost', root_page=self.home, is_default_site=True, port=80)
        join_list_migration.JoinListSeed.apply(None, None)

    def signup_forms(self, html: str) -> list[str]:
        """Each form on the page that posts to the public signup URL."""
        return re.findall(r'<form\b[^>]*subscribers/new/[^>]*>.*?</form>', html, flags=re.DOTALL)

    def test_home_and_join_page_embed_the_managed_widget(self) -> None:
        """Home, including its footer, and /unirse/ load the script and the widget."""
        for path in ('/', '/unirse/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                forms = self.signup_forms(html)
                self.assertGreaterEqual(len(forms), 1)
                for form_html in forms:
                    self.assertIn('class="cf-turnstile"', form_html)
                    self.assertIn(f'data-sitekey="{SITE_KEY}"', form_html)
                    self.assertNotIn('data-appearance', form_html)
                    self.assertIn('https://challenges.cloudflare.com/turnstile/v0/api.js', form_html)

    def test_widget_stays_out_when_the_site_key_is_empty(self) -> None:
        """Dev without a site key does not load the Cloudflare script."""
        with override_settings(CICD_TURNSTILE_SITE_KEY='', CICD_TURNSTILE_SECRET_KEY=''):
            for path in ('/', '/unirse/'):
                with self.subTest(path=path):
                    response = self.client.get(path)
                    html = response.content.decode()
                    self.assertIn('subscribers/new/', html)
                    self.assertNotIn('challenges.cloudflare.com', html)
                    self.assertNotIn('cf-turnstile', html)
