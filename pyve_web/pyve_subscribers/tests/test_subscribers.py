"""Altas de la lista, verificación del correo y los asuntos que salen."""

from django.conf import settings
from django.contrib.admin.sites import AdminSite
from django.core.cache import cache
from django.contrib.messages import get_messages
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.core import mail
from django.core.signing import TimestampSigner
from django.http import HttpRequest, HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from pyve_web.pyve_site.core.brand import EMAIL_WORDMARK_RELATIVE, email_wordmark_url
from pyve_web.pyve_subscribers.admin import PyVESubscriberModelAdmin
from pyve_web.pyve_subscribers.models import PyVESubscriberModel, subscriber_subject_prefix


class SubscriberTests(TestCase):
    def setUp(self):
        """Deja el idioma en español y vacía el tope por IP, que vive en la caché del proceso."""
        translation.activate('es')
        self.addCleanup(translation.deactivate)
        cache.clear()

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

        # Sale la verificación. El aviso al administrador espera a que confirmen.
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verifica tu correo electrónico', mail.outbox[0].subject)
        self.assertIn('john@example.com', mail.outbox[0].to)
        self.assertNotIn('Nuevo Suscriptor', mail.outbox[0].subject)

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

        # La bienvenida y, una sola vez, el aviso al administrador.
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('Bienvenido a Python Venezuela', mail.outbox[0].subject)
        self.assertIn('Nuevo Suscriptor', mail.outbox[1].subject)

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
        """Volver a enviar no cambia el nombre ni el país, y reenvía la verificación."""
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Original',
            last_name='User',
            email='unverified@example.com',
            country='VE',
            source='portada',
            verified=False,
        )
        mail.outbox = []

        url = reverse('pyve_subscribers:subscribe-new')
        data = {
            'first_name': 'Updated',
            'last_name': 'Name',
            'email': 'unverified@example.com',
            'country': 'CO',
            'source': 'otra',
        }

        response = self.client.post(url, data)
        self.assertRedirects(response, '/')

        # Sigue habiendo un solo suscriptor, con los datos del primer alta.
        self.assertEqual(PyVESubscriberModel.objects.count(), 1)
        subscriber.refresh_from_db()
        self.assertEqual(subscriber.first_name, 'Original')
        self.assertEqual(subscriber.last_name, 'User')
        self.assertEqual(str(subscriber.country), 'VE')
        self.assertEqual(subscriber.source, 'portada')
        self.assertFalse(subscriber.verified)

        # El visitante ve el mismo aviso. No se dice si el correo ya estaba.
        self.assertIn(
            '¡Gracias por registrarte! Por favor, revisa tu correo para verificar tu cuenta.',
            [str(item.message) for item in get_messages(request=response.wsgi_request)],
        )

        # Solo se reenvía la verificación. El administrador no recibe nada.
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verifica tu correo electrónico', mail.outbox[0].subject)
        self.assertNotIn('Nuevo Suscriptor', mail.outbox[0].subject)

    def test_second_confirm_does_not_email_the_admin_again(self) -> None:
        """Confirmar avisa al administrador una vez. La segunda visita no avisa."""
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-otra-vez@example.com',
            country='VE',
            verified=False,
        )
        mail.outbox = []
        token = TimestampSigner().sign(str(subscriber.uuid))
        url = reverse('pyve_subscribers:verify-email', kwargs={'token': token})

        first = self.client.get(url)
        self.assertRedirects(first, '/')
        self.assertEqual(sum('Nuevo Suscriptor' in item.subject for item in mail.outbox), 1)

        second = self.client.get(url)
        self.assertRedirects(second, '/')
        self.assertEqual(sum('Nuevo Suscriptor' in item.subject for item in mail.outbox), 1)
        subscriber.refresh_from_db()
        self.assertTrue(subscriber.verified)
        self.assertEqual(subscriber.first_name, 'Ana')
        self.assertEqual(str(subscriber.country), 'VE')

    def test_verified_resubmit_keeps_name_and_country(self) -> None:
        """Un correo ya verificado tampoco cambia nombre ni país desde el formulario."""
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-verificada@example.com',
            country='VE',
            verified=True,
        )
        mail.outbox = []
        response = self.client.post(
            reverse('pyve_subscribers:subscribe-new'),
            {
                'first_name': 'Otra',
                'last_name': 'Persona',
                'email': 'ana-verificada@example.com',
                'country': 'CO',
            },
        )
        self.assertRedirects(response, '/')
        subscriber.refresh_from_db()
        self.assertEqual(subscriber.first_name, 'Ana')
        self.assertEqual(subscriber.last_name, 'Rivas')
        self.assertEqual(str(subscriber.country), 'VE')
        self.assertTrue(subscriber.verified)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(
            'Tus datos han sido actualizados. ¡Gracias por seguir con nosotros!',
            [str(item.message) for item in get_messages(request=response.wsgi_request)],
        )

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
        """El aviso al administrador, al confirmar el correo, abre con [DEV PyVE ADMIN]."""
        self.assertEqual(settings.EMAIL_SUBJECT_PREFIX, '[DEV PyVE ADMIN] ')
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-admin@example.com',
            verified=False,
        )
        mail.outbox = []
        token = TimestampSigner().sign(str(subscriber.uuid))
        url = reverse('pyve_subscribers:verify-email', kwargs={'token': token})
        self.client.get(url)
        notices = [item for item in mail.outbox if 'Nuevo Suscriptor' in item.subject]
        self.assertEqual(len(notices), 1)
        self.assertTrue(notices[0].subject.startswith('[DEV PyVE ADMIN]'))

    def test_production_admin_prefix_is_unchanged(self) -> None:
        """Producción sigue anunciando los avisos con [PyVE ADMIN]."""
        source = (settings.BASE_DIR / 'pyve_web' / 'settings' / 'prod.py').read_text(encoding='utf-8')
        self.assertIn("EMAIL_SUBJECT_PREFIX = '[PyVE ADMIN] '", source)

    def html_body(self, message) -> str:
        """Saca el HTML del correo, que viaja como alternativa."""
        return message.alternatives[0][0]

    def admin_request(self) -> HttpRequest:
        """Arma una petición con sesión y mensajes, para correr una acción del admin."""
        request = RequestFactory().post(path='/admin/suscriptores/')
        SessionMiddleware(get_response=lambda request: HttpResponse()).process_request(request=request)
        request.session.save()
        MessageMiddleware(get_response=lambda request: HttpResponse()).process_request(request=request)
        return request

    def test_unverified_signup_does_not_send_welcome(self) -> None:
        """Apuntarse sin verificar manda la confirmación, no la bienvenida ni el aviso."""
        PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-nueva@example.com',
            verified=False,
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verifica tu correo electrónico', mail.outbox[0].subject)
        self.assertNotIn('Bienvenido a Python Venezuela', mail.outbox[0].subject)
        self.assertNotIn('Nuevo Suscriptor', mail.outbox[0].subject)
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

    def test_whatsapp_invite_renders_the_link_and_the_forward_note(self) -> None:
        """La invitación muestra el enlace del grupo, pide reenviar el correo y no menciona Telegram."""
        invite = (
            'Queremos invitarte al grupo de WhatsApp de Python Venezuela. '
            'Ahí se conversa, se comparten los avisos y se conoce la gente.'
        )
        forward = (
            'Si conoces a alguien a quien le interese Python, reenvía este correo '
            'a tus amigos, colegas y contactos para que también se sumen a la comunidad.'
        )
        group_url = 'https://chat.whatsapp.com/invitacion-de-prueba'
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-invitacion@example.com',
            verified=True,
        )
        mail.outbox = []
        with override_settings(WHATSAPP_GROUP_URL=group_url):
            sent = subscriber.send_whatsapp_invite_email()

        self.assertTrue(sent)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        html = self.html_body(message=message)
        self.assertEqual(message.to, ['ana-invitacion@example.com'])
        self.assertIn(invite, message.body)
        self.assertIn(forward, message.body)
        self.assertIn(group_url, message.body)
        self.assertIn(invite, html)
        self.assertIn(forward, html)
        self.assertIn(group_url, html)
        self.assertIn(f'href="{group_url}"', html)
        self.assertIn('Únete al grupo de WhatsApp', html)
        self.assertIn('El equipo de Python Venezuela', message.body)
        self.assertIn('El equipo de Python Venezuela', html)
        self.assertIn(f'src="{email_wordmark_url()}"', html)
        self.assertIn('width="600"', html)
        self.assertNotIn('<style', html.lower())
        self.assertNotIn('CI73RpI4SOO0NoPU5jjXZN', message.body)
        self.assertNotIn('CI73RpI4SOO0NoPU5jjXZN', html)
        for forbidden in ('telegram', 't.me', 'fundador', 'founder', 'miguel sanda'):
            self.assertNotIn(forbidden, message.body.lower())
            self.assertNotIn(forbidden, html.lower())

    def test_whatsapp_invite_subject_follows_the_environment(self) -> None:
        """El asunto usa [DEV PyVE] fuera de producción y [PyVE] cuando IS_PROD está activo."""
        subject = 'Únete a la comunidad de Python Venezuela en WhatsApp'
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-asunto-whatsapp@example.com',
            verified=True,
        )
        mail.outbox = []
        group_url = 'https://chat.whatsapp.com/invitacion-de-prueba'
        with override_settings(WHATSAPP_GROUP_URL=group_url):
            subscriber.send_whatsapp_invite_email()
        dev_subject = mail.outbox[0].subject
        self.assertTrue(dev_subject.startswith('[DEV PyVE] '))
        self.assertIn(subject, dev_subject)

        mail.outbox = []
        with override_settings(IS_PROD=True, WHATSAPP_GROUP_URL=group_url):
            subscriber.send_whatsapp_invite_email()
        prod_subject = mail.outbox[0].subject
        self.assertTrue(prod_subject.startswith('[PyVE] '))
        self.assertNotIn('[DEV PyVE]', prod_subject)
        self.assertIn(subject, prod_subject)

    def test_empty_whatsapp_url_skips_the_invite(self) -> None:
        """Sin enlace del grupo, la invitación no se manda."""
        subscriber = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-sin-enlace@example.com',
            verified=True,
        )
        mail.outbox = []
        with override_settings(WHATSAPP_GROUP_URL=''):
            sent = subscriber.send_whatsapp_invite_email()
        self.assertFalse(sent)
        self.assertEqual(len(mail.outbox), 0)

        with override_settings(WHATSAPP_GROUP_URL='   '):
            sent_blank = subscriber.send_whatsapp_invite_email()
        self.assertFalse(sent_blank)
        self.assertEqual(len(mail.outbox), 0)

    def test_whatsapp_invite_admin_action_counts_sent_and_skipped(self) -> None:
        """La acción manda solo a quien tiene el correo verificado y sigue activo, y reporta las cifras."""
        verified = PyVESubscriberModel.objects.create(
            first_name='Ana',
            last_name='Rivas',
            email='ana-activa@example.com',
            verified=True,
            active=True,
        )
        PyVESubscriberModel.objects.create(
            first_name='Luis',
            last_name='Perez',
            email='luis-sin-verificar@example.com',
            verified=False,
            active=True,
        )
        PyVESubscriberModel.objects.create(
            first_name='Carmen',
            last_name='Diaz',
            email='carmen-inactiva@example.com',
            verified=True,
            active=False,
        )
        mail.outbox = []

        self.assertIn('send_whatsapp_invite_email', PyVESubscriberModelAdmin.actions)
        self.assertEqual(
            PyVESubscriberModelAdmin.send_whatsapp_invite_email.short_description,
            'Enviar invitación a WhatsApp',
        )

        request = self.admin_request()
        model_admin = PyVESubscriberModelAdmin(model=PyVESubscriberModel, admin_site=AdminSite())
        with override_settings(WHATSAPP_GROUP_URL='https://chat.whatsapp.com/invitacion-de-prueba'):
            model_admin.send_whatsapp_invite_email(
                request=request,
                queryset=PyVESubscriberModel.objects.all(),
            )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [verified.email])
        stored = [item.message for item in get_messages(request=request)]
        self.assertEqual(stored, ['Invitaciones a WhatsApp enviadas: 1. Omitidas: 2.'])
