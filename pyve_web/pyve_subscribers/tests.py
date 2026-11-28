from django.test import TestCase
from django.urls import reverse
from django.core import mail
from django.core.signing import TimestampSigner
from django.utils import translation
from pyve_web.pyve_subscribers.models import PyVESubscriberModel


class SubscriberTests(TestCase):
    def setUp(self):
        translation.activate('es')
        self.addCleanup(translation.deactivate)

    def test_english_actions_redirect_to_english_home(self):
        response = self.client.post('/en/subscribers/new/', {'email': 'not-an-email'})
        self.assertRedirects(response, '/en/', fetch_redirect_response=False)

        response = self.client.get('/en/subscribers/verify/invalid-token/')
        self.assertRedirects(response, '/en/', fetch_redirect_response=False)

    def test_english_signup_sends_localized_verification_link(self):
        response = self.client.post('/en/subscribers/new/', {'email': 'john@example.com'})
        self.assertRedirects(response, '/en/', fetch_redirect_response=False)
        self.assertIn('/en/subscribers/verify/', mail.outbox[0].body)

    def test_subscribe_success_sends_verification(self):
        url = reverse('pyve_subscribers:subscribe-new')
        data = {'first_name': 'John', 'last_name': 'Doe', 'email': 'john@example.com'}
        response = self.client.post(url, data)
        self.assertRedirects(response, '/')

        # Tiene que haber un suscriptor, y todavía sin verificar.
        self.assertEqual(PyVESubscriberModel.objects.count(), 1)
        subscriber = PyVESubscriberModel.objects.first()
        self.assertFalse(subscriber.verified)

        # Debieron salir el correo de verificación y el aviso al administrador.
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('Verifica tu correo electrónico', mail.outbox[0].subject)
        self.assertIn('john@example.com', mail.outbox[0].to)
        self.assertIn('Nuevo Suscriptor', mail.outbox[1].subject)

    def test_subscribe_invalid_email(self):
        url = reverse('pyve_subscribers:subscribe-new')
        data = {'first_name': 'John', 'last_name': 'Doe', 'email': 'not-an-email'}
        response = self.client.post(url, data)
        self.assertRedirects(response, '/')
        self.assertEqual(PyVESubscriberModel.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_verify_email_success(self):
        subscriber = PyVESubscriberModel.objects.create(
            first_name='John', last_name='Doe', email='john@example.com', verified=False
        )
        # Vacía la bandeja que llenó la señal de post_save.
        mail.outbox = []

        signer = TimestampSigner()
        token = signer.sign(str(subscriber.uuid))
        url = reverse('pyve_subscribers:verify-email', kwargs={'token': token})

        response = self.client.get(url)
        self.assertRedirects(response, '/')

        subscriber.refresh_from_db()
        self.assertTrue(subscriber.verified)

        # Debió salir el correo de bienvenida.
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Bienvenido a Python Venezuela', mail.outbox[0].subject)

    def test_verify_email_invalid_token(self):
        subscriber = PyVESubscriberModel.objects.create(
            first_name='John', last_name='Doe', email='john@example.com', verified=False
        )
        url = reverse('pyve_subscribers:verify-email', kwargs={'token': 'invalid-token'})

        response = self.client.get(url)
        self.assertRedirects(response, '/')

        subscriber.refresh_from_db()
        self.assertFalse(subscriber.verified)

    def test_subscribe_duplicate_email_unverified_resends_verification(self):
        # Crea un suscriptor que todavía no verificó.
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Original', last_name='User', email='unverified@example.com', verified=False
        )
        mail.outbox = []

        url = reverse('pyve_subscribers:subscribe-new')
        data = {'first_name': 'Updated', 'last_name': 'Name', 'email': 'unverified@example.com'}

        response = self.client.post(url, data)
        self.assertRedirects(response, '/')

        # Sigue habiendo un solo suscriptor.
        self.assertEqual(PyVESubscriberModel.objects.count(), 1)

        # Los datos sí se actualizaron.
        subscriber.refresh_from_db()
        self.assertEqual(subscriber.first_name, 'Updated')

        # El correo de verificación debió salir otra vez.
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verifica tu correo electrónico', mail.outbox[0].subject)
