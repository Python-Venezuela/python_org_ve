"""Altas de la lista, verificación del correo y los asuntos que salen."""

from django.conf import settings
from django.core import mail
from django.core.signing import TimestampSigner
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from pyve_web.pyve_site.core.brand import EMAIL_WORDMARK_RELATIVE, email_wordmark_url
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

    def html_body(self, message) -> str:
        """Saca el HTML del correo, que viaja como alternativa."""
        return message.alternatives[0][0]

    def test_unverified_signup_does_not_send_welcome(self) -> None:
        """Apuntarse sin verificar manda la confirmación y el aviso, no la bienvenida."""
        PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-nueva@example.com',
            verified=False,
        )
        self.assertEqual(len(mail.outbox), 2)
        subjects = [item.subject for item in mail.outbox]
        self.assertFalse(any('Bienvenido a Python Venezuela' in subject for subject in subjects))
        self.assertFalse(PyVESubscriberModel.objects.get(email='ana-nueva@example.com').verified)

    def test_welcome_invites_to_whatsapp_in_spanish_and_english(self) -> None:
        """La bienvenida, en los dos idiomas, invita al grupo y muestra la URL del ajuste."""
        invite_es = 'Cuando quieras conversar con la comunidad, entra al grupo de WhatsApp. Ahí es donde se habla.'
        invite_en = 'When you want to talk with the community, join the WhatsApp group. That is where people talk.'
        url = settings.WHATSAPP_GROUP_URL

        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-bienvenida@example.com',
            verified=True,
        )
        mail.outbox = []
        with translation.override('es'):
            subscriber.send_welcome_email()
        spanish = mail.outbox[0]
        spanish_html = self.html_body(message=spanish)
        self.assertIn(invite_es, spanish.body)
        self.assertIn(url, spanish.body)
        self.assertIn(invite_es, spanish_html)
        self.assertIn(url, spanish_html)
        self.assertIn(f'href="{url}"', spanish_html)

        mail.outbox = []
        with translation.override('en'):
            subscriber.send_welcome_email()
        english = mail.outbox[0]
        english_html = self.html_body(message=english)
        self.assertIn(invite_en, english.body)
        self.assertIn(url, english.body)
        self.assertIn(invite_en, english_html)
        self.assertIn(url, english_html)
        self.assertNotIn(invite_es, english.body)

    def test_welcome_follows_a_custom_whatsapp_url(self) -> None:
        """Cambiar WHATSAPP_GROUP_URL cambia el enlace del correo de bienvenida."""
        custom = 'https://chat.whatsapp.com/enlace-de-prueba'
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-enlace@example.com',
            verified=True,
        )
        mail.outbox = []
        with override_settings(WHATSAPP_GROUP_URL=custom):
            subscriber.send_welcome_email()
        message = mail.outbox[0]
        self.assertIn(custom, message.body)
        self.assertIn(custom, self.html_body(message=message))
        self.assertNotIn('CI73RpI4SOO0NoPU5jjXZN', message.body)
        self.assertNotIn('CI73RpI4SOO0NoPU5jjXZN', self.html_body(message=message))

    def test_empty_whatsapp_setting_omits_the_welcome_block(self) -> None:
        """Sin invitación, la bienvenida no menciona el grupo ni deja un enlace vacío."""
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-sin-grupo@example.com',
            verified=True,
        )
        mail.outbox = []
        with override_settings(WHATSAPP_GROUP_URL=''):
            subscriber.send_welcome_email()
        message = mail.outbox[0]
        html = self.html_body(message=message)
        self.assertNotIn('chat.whatsapp.com', message.body)
        self.assertNotIn('chat.whatsapp.com', html)
        self.assertNotIn('WhatsApp', message.body)
        self.assertNotIn('WhatsApp', html)

    def test_mail_logo_uses_the_public_brand_bucket(self) -> None:
        """El logo es un PNG https del bucket de desarrollo, y del de producción si se cambia el ajuste."""
        dev_base = 'https://pyve-dev.atl1.cdn.digitaloceanspaces.com/public/pyve_branding'
        prod_base = 'https://pyve-prod.atl1.cdn.digitaloceanspaces.com/public/pyve_branding'
        self.assertEqual(settings.BRAND_PUBLIC_BASE_URL, dev_base)
        url = email_wordmark_url()
        self.assertEqual(url, f'{dev_base}/{EMAIL_WORDMARK_RELATIVE}')
        self.assertTrue(url.startswith('https://'))
        self.assertTrue(url.endswith('.png'))
        self.assertNotIn('.svg', url)
        self.assertNotIn('?', url)

        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-logo@example.com',
            verified=True,
        )
        mail.outbox = []
        subscriber.send_welcome_email()
        html = self.html_body(message=mail.outbox[0])
        self.assertIn(f'src="{url}"', html)
        self.assertIn('alt="Python Venezuela"', html)
        self.assertIn('width="600"', html)
        self.assertNotIn('<style', html.lower())
        self.assertNotIn('/brand/wordmark-navy.png', html)

        mail.outbox = []
        with override_settings(BRAND_PUBLIC_BASE_URL=prod_base):
            prod_url = email_wordmark_url()
            subscriber.send_welcome_email()
        self.assertEqual(prod_url, f'{prod_base}/{EMAIL_WORDMARK_RELATIVE}')
        self.assertIn(f'src="{prod_url}"', self.html_body(message=mail.outbox[0]))
        self.assertNotIn('pyve-dev.atl1.cdn.digitaloceanspaces.com', self.html_body(message=mail.outbox[0]))

        prod_settings = (settings.BASE_DIR / 'pyve_web' / 'settings' / 'prod.py').read_text(encoding='utf-8')
        self.assertIn(f"BRAND_PUBLIC_BASE_URL = '{prod_base}'", prod_settings)

    def test_verification_uses_the_layout_without_whatsapp(self) -> None:
        """La verificación comparte el diseño, y no invita al grupo."""
        PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-verifica@example.com',
            verified=False,
        )
        message = mail.outbox[0]
        html = self.html_body(message=message)
        self.assertIn('Verifica tu correo electrónico', message.subject)
        self.assertNotIn('chat.whatsapp.com', message.body)
        self.assertNotIn('chat.whatsapp.com', html)
        self.assertNotIn('WhatsApp', html)
        self.assertIn(f'src="{email_wordmark_url()}"', html)
        self.assertIn('width="600"', html)
        self.assertNotIn('<style', html.lower())
