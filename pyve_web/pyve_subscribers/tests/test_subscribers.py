"""Altas de la lista, verificación del correo y los asuntos que salen."""

from django.conf import settings
from django.core import mail
from django.core.signing import TimestampSigner
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from pyve_web.pyve_subscribers.models import PyVESubscriberModel, subscriber_subject_prefix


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

    def test_dev_subjects_start_with_the_dev_prefix(self) -> None:
        """Fuera de producción, verificación y bienvenida arrancan con [DEV PyVE]."""
        self.assertFalse(settings.IS_PROD)
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana@example.com',
            verified=False,
        )
        self.assertTrue(mail.outbox[0].subject.startswith('[DEV PyVE] '))
        self.assertEqual(subscriber_subject_prefix(), '[DEV PyVE] ')

        mail.outbox = []
        subscriber.verified = True
        subscriber.send_welcome_email()
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(mail.outbox[0].subject.startswith('[DEV PyVE] '))

    def test_production_subjects_keep_the_plain_prefix(self) -> None:
        """Con IS_PROD, el asunto lleva [PyVE] y no arrastra la marca de desarrollo."""
        with override_settings(IS_PROD=True):
            self.assertEqual(subscriber_subject_prefix(), '[PyVE] ')
            PyVESubscriberModel.objects.create(
                first_name='Ana',
                last_name='Rivas',
                email='ana-prod@example.com',
                verified=False,
            )
            verification = mail.outbox[0].subject
            self.assertTrue(verification.startswith('[PyVE] '))
            self.assertNotIn('[DEV PyVE]', verification)

            subscriber = PyVESubscriberModel.objects.get(email='ana-prod@example.com')
            mail.outbox = []
            subscriber.verified = True
            subscriber.send_welcome_email()
            welcome = mail.outbox[0].subject
            self.assertTrue(welcome.startswith('[PyVE] '))
            self.assertNotIn('[DEV PyVE]', welcome)

        self.assertEqual(subscriber_subject_prefix(), '[DEV PyVE] ')

    def test_admin_notice_uses_the_dev_admin_prefix(self) -> None:
        """El aviso al administrador, con los ajustes de desarrollo, abre con [DEV PyVE ADMIN]."""
        self.assertEqual(settings.EMAIL_SUBJECT_PREFIX, '[DEV PyVE ADMIN] ')
        PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-admin@example.com',
            verified=False,
        )
        notice = mail.outbox[1]
        self.assertTrue(notice.subject.startswith('[DEV PyVE ADMIN]'))
        self.assertIn('Nuevo Suscriptor', notice.subject)

    def test_production_admin_prefix_is_unchanged(self) -> None:
        """Producción sigue anunciando los avisos con [PyVE ADMIN]."""
        source = (settings.BASE_DIR / 'pyve_web' / 'settings' / 'prod.py').read_text(encoding='utf-8')
        self.assertIn("EMAIL_SUBJECT_PREFIX = '[PyVE ADMIN] '", source)
