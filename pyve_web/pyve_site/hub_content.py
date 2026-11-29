"""Textos en español e inglés del hub comunitario de PyVE."""

from datetime import datetime
from zoneinfo import ZoneInfo

from wagtail.models import Page

from pyve_web.pyve_site.legacy_content import LegacyCatalog
from pyve_web.pyve_site.models import (
    AboutPageModel,
    CodeOfConductPageModel,
    ContributePageModel,
    EventIndexPageModel,
    EventPageModel,
    GovernancePageModel,
    LegacyPageModel,
    OrganizersPageModel,
    ResourcesPageModel,
)

PageContent = str | list[tuple[str, object]]


class HubPageSpec:
    """Títulos, slugs y cuerpo editable de una página del hub, en los dos idiomas."""

    def __init__(
        self,
        model: type[Page],
        spanish_title: str,
        english_title: str,
        spanish_slug: str,
        english_slug: str,
        spanish_description: str,
        english_description: str,
        content_field: str,
        spanish_content: PageContent,
        english_content: PageContent,
        draft: bool = False,
        spanish_intro: str = '',
        english_intro: str = '',
    ) -> None:
        """Guarda los campos que el comando escribe la primera vez que crea la página."""
        self.model = model
        self.spanish_title = spanish_title
        self.english_title = english_title
        self.spanish_slug = spanish_slug
        self.english_slug = english_slug
        self.spanish_description = spanish_description
        self.english_description = english_description
        self.content_field = content_field
        self.spanish_content = spanish_content
        self.english_content = english_content
        self.draft = draft
        self.spanish_intro = spanish_intro
        self.english_intro = english_intro

    def apply(self, page: Page, language: str) -> None:
        """Copia a la página el título, el slug, la descripción y el cuerpo de este idioma."""
        if language == HubContent.SPANISH:
            page.title = self.spanish_title
            page.slug = self.spanish_slug
            page.search_description = self.spanish_description
            setattr(page, self.content_field, self.spanish_content)
        else:
            page.title = self.english_title
            page.slug = self.english_slug
            page.search_description = self.english_description
            setattr(page, self.content_field, self.english_content)
        if self.draft:
            page.show_draft_notice = True
        intro = self.spanish_intro if language == HubContent.SPANISH else self.english_intro
        if intro and hasattr(page, 'intro') and self.content_field != 'intro':
            page.intro = intro


class HubEventSpec:
    """Un evento histórico que el comando de alta puede publicar en los dos idiomas."""

    def __init__(
        self,
        slug: str,
        spanish_title: str,
        english_title: str,
        spanish_location: str,
        english_location: str,
        spanish_summary: str,
        english_summary: str,
        start_at: datetime,
        end_at: datetime,
    ) -> None:
        """Guarda las fechas y la descripción corta que se ve en la página del evento."""
        self.slug = slug
        self.spanish_title = spanish_title
        self.english_title = english_title
        self.spanish_location = spanish_location
        self.english_location = english_location
        self.spanish_summary = spanish_summary
        self.english_summary = english_summary
        self.start_at = start_at
        self.end_at = end_at

    def summary(self, language: str) -> str:
        """Devuelve el resumen en texto plano del idioma pedido."""
        if language == HubContent.SPANISH:
            return self.spanish_summary
        return self.english_summary

    def description_html(self, language: str) -> str:
        """Envuelve el resumen en un párrafo para el campo de texto enriquecido."""
        return f'<p>{self.summary(language=language)}</p>'

    def location(self, language: str) -> str:
        """Devuelve el nombre del lugar en el idioma pedido."""
        if language == HubContent.SPANISH:
            return self.spanish_location
        return self.english_location

    def title(self, language: str) -> str:
        """Devuelve el título del evento en el idioma pedido."""
        if language == HubContent.SPANISH:
            return self.spanish_title
        return self.english_title


class HubProfileSpec:
    """El único perfil real con el que arranca el directorio."""

    def __init__(
        self,
        name: str,
        spanish_role: str,
        english_role: str,
        spanish_bio: str,
        english_bio: str,
    ) -> None:
        """Guarda la biografía de Miguel Sanda. El rol se queda vacío."""
        self.name = name
        self.spanish_role = spanish_role
        self.english_role = english_role
        self.spanish_bio = spanish_bio
        self.english_bio = english_bio

    def role(self, language: str) -> str:
        """Devuelve la etiqueta del rol en el idioma pedido."""
        if language == HubContent.SPANISH:
            return self.spanish_role
        return self.english_role

    def bio(self, language: str) -> str:
        """Devuelve el HTML de la biografía en el idioma pedido."""
        if language == HubContent.SPANISH:
            return self.spanish_bio
        return self.english_bio


class HubContent:
    """Arma el texto inicial del hub. Después, quien edita puede cambiar cada palabra."""

    SPANISH = 'es'
    ENGLISH = 'en'
    CONDUCT_EMAIL = 'conduct@python.org.ve'
    ADMIN_EMAIL = 'admin@python.org.ve'
    CONTACT_EMAIL = 'miguel@python.org.ve'
    REPOSITORY_URL = 'https://github.com/Python-Venezuela/python_org_ve'
    X_URL = 'https://x.com/PyVEOficial'
    SITE_URL = 'https://www.python.org.ve/'
    BLOG_URL = 'https://www.python.org.ve/blog/'
    OPEN_CALL_URL = 'https://www.python.org.ve/blog/convocatoria-abierta-comit%C3%A9-organizador-de-pyve/'
    COVENANT_URL = 'https://www.contributor-covenant.org/version/2/1/code_of_conduct/'
    PSF_CONDUCT_URL = 'https://policies.python.org/python.org/code-of-conduct/'

    @classmethod
    def caracas(cls) -> ZoneInfo:
        """Devuelve la zona America/Caracas que usan los eventos históricos."""
        return ZoneInfo(key=EventPageModel.DEFAULT_TIMEZONE)

    @classmethod
    def pages(cls) -> list[HubPageSpec]:
        """Devuelve cada página del hub, en el mismo orden del menú."""
        return [
            cls.about_page(),
            cls.legacy_page(),
            cls.conduct_page(),
            cls.contribute_page(),
            cls.governance_page(),
            cls.events_page(),
            cls.organizers_page(),
            cls.resources_page(),
        ]

    @classmethod
    def events(cls) -> list[HubEventSpec]:
        """Devuelve los dos eventos históricos cuya fecha sí tenemos clara."""
        zone = cls.caracas()
        pytatuy = HubEventSpec(
            slug='pytatuy-2019',
            spanish_title='PyTatuy 2019',
            english_title='PyTatuy 2019',
            spanish_location='Mérida, Venezuela',
            english_location='Mérida, Venezuela',
            spanish_summary=(
                'PyTatuy reunió a la comunidad pythonista en Mérida el 13 de septiembre de 2019. '
                'El horario de este calendario cubre esa jornada; no es una agenda hora por hora.'
            ),
            english_summary=(
                'PyTatuy brought the Python community together in Mérida on 13 September 2019. '
                'The hours on this calendar cover that day; they are not a talk-by-talk schedule.'
            ),
            start_at=datetime(year=2019, month=9, day=13, hour=9, minute=0, tzinfo=zone),
            end_at=datetime(year=2019, month=9, day=13, hour=18, minute=0, tzinfo=zone),
        )
        pyday = HubEventSpec(
            slug='pyday-caracas-2016',
            spanish_title='PyDay Caracas 2016',
            english_title='PyDay Caracas 2016',
            spanish_location='Universidad Central de Venezuela (UCV), Caracas',
            english_location='Central University of Venezuela (UCV), Caracas',
            spanish_summary=(
                'PyDay Caracas se hizo el 21 y 22 de abril de 2016 en la Universidad Central de Venezuela (UCV). '
                'El calendario marca esos dos días.'
            ),
            english_summary=(
                'PyDay Caracas was held on 21 and 22 April 2016 at the Central University of Venezuela (UCV). '
                'The calendar marks those two days.'
            ),
            start_at=datetime(year=2016, month=4, day=21, hour=9, minute=0, tzinfo=zone),
            end_at=datetime(year=2016, month=4, day=22, hour=18, minute=0, tzinfo=zone),
        )
        return [pytatuy, pyday]

    @classmethod
    def profile(cls) -> HubProfileSpec:
        """Devuelve el perfil público de Miguel Sanda. No se siembra a nadie más."""
        return HubProfileSpec(
            name='Miguel Sanda',
            spanish_role='',
            english_role='',
            spanish_bio=(
                '<p>Retomó Python Venezuela en 2026 y mantiene el punto de encuentro en '
                f'<a href="{cls.SITE_URL}">python.org.ve</a>. Es el contacto principal de la comunidad: '
                f'<a href="mailto:{cls.CONTACT_EMAIL}">{cls.CONTACT_EMAIL}</a>.</p>'
            ),
            english_bio=(
                '<p>Revived Python Venezuela in 2026 and keeps the community home at '
                f'<a href="{cls.SITE_URL}">python.org.ve</a>. He is the main contact: '
                f'<a href="mailto:{cls.CONTACT_EMAIL}">{cls.CONTACT_EMAIL}</a>.</p>'
            ),
        )

    @staticmethod
    def sections(parts: list[tuple[str, str]]) -> list[tuple[str, str]]:
        """Convierte pares de título y HTML en bloques del stream."""
        blocks: list[tuple[str, str]] = []
        for heading, html in parts:
            blocks.append(('heading', heading))
            blocks.append(('paragraph', html))
        return blocks

    @classmethod
    def about_page(cls) -> HubPageSpec:
        """Qué es PyVE, para qué existe y las fechas que la gente sí recuerda."""
        spanish = cls.sections(
            parts=[
                (
                    'Qué es PyVE',
                    '<p>Python Venezuela, PyVE, es la comunidad de personas que usan Python en Venezuela '
                    'y de venezolanos que programan en Python vivan donde vivan. No es un club cerrado. '
                    'Si escribes Python, lo enseñas, lo estudias o apenas estás empezando, hay un lugar para ti.</p>',
                ),
                (
                    'Misión',
                    '<p>Queremos conectar a la comunidad, compartir lo que sabemos y usar Python para resolver '
                    'problemas reales. El espacio tiene que ser respetuoso, abierto y útil, hecho por la gente '
                    'que participa: dentro del país y afuera.</p>'
                    '<ul>'
                    '<li>Conectar a pythonistas venezolanos, estén donde estén.</li>'
                    '<li>Compartir conocimiento sin pedir permiso para aprender.</li>'
                    '<li>Impulsar proyectos con impacto, no solo anuncios.</li>'
                    '<li>Cuidar una comunidad en la que la gente nueva pueda quedarse.</li>'
                    '</ul>',
                ),
                (
                    'Historia',
                    '<p>PyVE no empezó en 2026. Esta es la línea que la comunidad reconoce:</p>'
                    '<ul>'
                    '<li><strong>2008.</strong> Encuentro Python, uno de los primeros espacios para hablar de Python en el país.</li>'
                    '<li><strong>2012.</strong> PyConVE, la conferencia nacional.</li>'
                    '<li><strong>2013.</strong> Primera edición de PyTatuy, en Mérida. Hubo nuevas ediciones en 2016 y 2019.</li>'
                    '<li><strong>2 de febrero de 2015.</strong> Se funda la Fundación Python de Venezuela.</li>'
                    '<li><strong>21 y 22 de abril de 2016.</strong> PyDay Caracas, en la Universidad Central de Venezuela (UCV).</li>'
                    '<li><strong>13 de septiembre de 2019.</strong> PyTatuy en Mérida.</li>'
                    '<li><strong>2026.</strong> Miguel Sanda retoma la comunidad a través de '
                    f'<a href="{cls.SITE_URL}">python.org.ve</a>.</li>'
                    '</ul>'
                    '<p>Después de unos años más quietos, el sitio volvió a ser el punto de encuentro público. '
                    'La historia sigue, y esta vez la escribimos entre más gente.</p>',
                ),
            ]
        )
        english = cls.sections(
            parts=[
                (
                    'What PyVE is',
                    '<p>Python Venezuela, PyVE, is the community of people who use Python in Venezuela and of '
                    'Venezuelans who write Python wherever they live. It is not a closed club. If you write Python, '
                    'teach it, study it, or you are just starting, there is room for you.</p>',
                ),
                (
                    'Mission',
                    '<p>We want to connect the community, share what we know, and use Python on real problems. '
                    'The space has to stay respectful, open, and useful, built by the people who take part, '
                    'inside the country and abroad.</p>'
                    '<ul>'
                    '<li>Connect Venezuelan Pythonistas, wherever they are.</li>'
                    '<li>Share knowledge without asking permission to learn.</li>'
                    '<li>Push projects that matter, not just announcements.</li>'
                    '<li>Keep a community where newcomers can stay.</li>'
                    '</ul>',
                ),
                (
                    'History',
                    '<p>PyVE did not start in 2026. This is the timeline the community recognizes:</p>'
                    '<ul>'
                    '<li><strong>2008.</strong> Encuentro Python, one of the first gatherings to talk about Python in the country.</li>'
                    '<li><strong>2012.</strong> PyConVE, the national conference.</li>'
                    '<li><strong>2013.</strong> First PyTatuy, in Mérida. Later editions were held in 2016 and 2019.</li>'
                    '<li><strong>2 February 2015.</strong> The Fundación Python de Venezuela is founded.</li>'
                    '<li><strong>21–22 April 2016.</strong> PyDay Caracas, at the Central University of Venezuela (UCV).</li>'
                    '<li><strong>13 September 2019.</strong> PyTatuy in Mérida.</li>'
                    '<li><strong>2026.</strong> Miguel Sanda revived the community through '
                    f'<a href="{cls.SITE_URL}">python.org.ve</a>.</li>'
                    '</ul>'
                    '<p>After a quieter stretch, the site is again the public meeting point. '
                    'The story continues, and more people are writing it this time.</p>',
                ),
            ]
        )
        return HubPageSpec(
            model=AboutPageModel,
            spanish_title='Quiénes somos',
            english_title='About',
            spanish_slug='acerca',
            english_slug='acerca',
            spanish_description='Qué es Python Venezuela, para qué existe y cómo llegó hasta aquí.',
            english_description='What Python Venezuela is, why it exists, and how it got here.',
            content_field='body',
            spanish_content=spanish,
            english_content=english,
        )

    @classmethod
    def legacy_page(cls) -> HubPageSpec:
        """La página Legado. Las secciones de archivo viven en el catálogo, no en el editor."""
        spanish = LegacyCatalog.for_language(language=cls.SPANISH)
        english = LegacyCatalog.for_language(language=cls.ENGLISH)
        return HubPageSpec(
            model=LegacyPageModel,
            spanish_title='Legado',
            english_title='Legacy',
            spanish_slug='legado',
            english_slug='legado',
            spanish_description=(
                'Archivo del trabajo que la comunidad de Python Venezuela ya había hecho: '
                'entrevistas, eventos, repositorios y créditos.'
            ),
            english_description=(
                'Archive of work the Python Venezuela community had already done: '
                'interviews, events, repositories, and credits.'
            ),
            content_field='intro',
            spanish_content=spanish.intro_html(),
            english_content=english.intro_html(),
        )

    @classmethod
    def conduct_page(cls) -> HubPageSpec:
        """Un borrador de código de conducta en español venezolano, adaptado del Covenant y de la PSF."""
        spanish = cls.sections(
            parts=[
                (
                    'Este texto es un BORRADOR',
                    '<p><strong>BORRADOR.</strong> La comunidad todavía lo está conversando. Sirve como punto de '
                    'partida, no como la versión definitiva. Si quieres proponer un cambio, escribe a '
                    f'<a href="mailto:{cls.CONDUCT_EMAIL}">{cls.CONDUCT_EMAIL}</a> o a '
                    f'<a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a>.</p>',
                ),
                (
                    'Nuestro compromiso',
                    '<p>PyVE es un espacio para aprender, compartir y construir juntos. Participa gente de distintas '
                    'edades, ciudades, experiencias y formas de vivir. Nos tratamos con respeto, también cuando no '
                    'estamos de acuerdo.</p>',
                ),
                (
                    'Comportamiento que esperamos',
                    '<ul>'
                    '<li>Tratar a las demás personas con respeto y buena fe.</li>'
                    '<li>Hablar del trabajo, no de la persona, cuando haya una crítica.</li>'
                    '<li>Escuchar y dejar hablar, sobre todo a quien recién llega.</li>'
                    '<li>Usar un lenguaje claro. Nada de insultos, apodos ofensivos ni chistes a costa de otra persona.</li>'
                    '<li>Respetar el nombre, los pronombres y los límites que cada quien indique.</li>'
                    '<li>Pedir ayuda y ofrecerla cuando puedas.</li>'
                    '<li>Si alguien te dice que pares, paras.</li>'
                    '</ul>',
                ),
                (
                    'Comportamiento que no vamos a aceptar',
                    '<ul>'
                    '<li>Acoso, intimidación o amenazas, en público o en privado.</li>'
                    '<li>Comentarios despectivos por género, identidad, orientación sexual, edad, discapacidad, '
                    'apariencia, nacionalidad, origen, idioma, religión o experiencia técnica.</li>'
                    '<li>Contacto sexual no deseado, insinuaciones insistentes, o compartir material sexual sin que te lo pidan.</li>'
                    '<li>Publicar datos privados de otra persona (dirección, teléfono, correo personal, documentos) sin su permiso.</li>'
                    '<li>Interrumpir una y otra vez una charla, un canal o un evento para callar a alguien.</li>'
                    '<li>Hacerse pasar por otra persona o por la comunidad.</li>'
                    '</ul>',
                ),
                (
                    'Dónde aplica',
                    '<p>Este código aplica en los canales en línea de PyVE (el sitio, el correo, las redes, los chats '
                    'y cualquier grupo que usemos a nombre de la comunidad) y en los eventos presenciales o virtuales '
                    'que organicemos. También aplica cuando alguien representa a PyVE en otro espacio.</p>',
                ),
                (
                    'Cómo avisar',
                    '<p>Si ves o vives una situación que no debería pasar, escríbenos. No tienes que tener '
                    '“pruebas perfectas” para avisar.</p>'
                    '<ul>'
                    f'<li><a href="mailto:{cls.CONDUCT_EMAIL}">{cls.CONDUCT_EMAIL}</a></li>'
                    f'<li><a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a></li>'
                    '</ul>'
                    '<p>Cuéntanos qué pasó, cuándo, en qué canal o evento, y quiénes estaban. Si puedes, incluye '
                    'enlaces o capturas. Vamos a tratar el reporte con discreción y te vamos a responder.</p>'
                    '<p>Si el reporte involucra a quien administra esos correos, dilo en el mensaje. Le pediremos a '
                    'otra persona del comité que lo vea, para que nadie decida sobre su propio caso.</p>',
                ),
                (
                    'Qué hacemos cuando llega un reporte',
                    '<ol>'
                    '<li>Confirmamos que recibimos el mensaje.</li>'
                    '<li>Revisamos lo ocurrido y escuchamos a las personas involucradas.</li>'
                    '<li>Decidimos una medida proporcional: una advertencia, un límite de participación, o retirar '
                    'a la persona del canal o del evento.</li>'
                    '<li>Le contamos a quien reportó lo que se pueda decir sin exponer a nadie.</li>'
                    '</ol>'
                    '<p>Las medidas las toma el comité organizador, o quien el comité designe para ese caso.</p>',
                ),
                (
                    'Atribución',
                    '<p>Este borrador se adapta del '
                    f'<a href="{cls.COVENANT_URL}">Contributor Covenant 2.1</a> y de la '
                    f'<a href="{cls.PSF_CONDUCT_URL}">política de código de conducta de la Python Software Foundation</a>. '
                    'El tono y los ejemplos se ajustaron a la comunidad de Python Venezuela. No es una traducción oficial.</p>',
                ),
            ]
        )
        english = cls.sections(
            parts=[
                (
                    'This text is a DRAFT',
                    '<p><strong>DRAFT.</strong> The community is still talking through it. It is a starting point, '
                    'not the final version. To suggest a change, write to '
                    f'<a href="mailto:{cls.CONDUCT_EMAIL}">{cls.CONDUCT_EMAIL}</a> or '
                    f'<a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a>.</p>',
                ),
                (
                    'Our commitment',
                    '<p>PyVE is a place to learn, share, and build together. People of different ages, cities, '
                    'backgrounds, and lives take part. We treat each other with respect, including when we disagree.</p>',
                ),
                (
                    'Behavior we expect',
                    '<ul>'
                    '<li>Treat other people with respect and good faith.</li>'
                    '<li>Critique the work, not the person.</li>'
                    '<li>Listen and leave room, especially for someone who just arrived.</li>'
                    "<li>Use clear language. No insults, offensive nicknames, or jokes at someone else's expense.</li>"
                    '<li>Respect the name, pronouns, and boundaries each person states.</li>'
                    '<li>Ask for help, and offer it when you can.</li>'
                    '<li>If someone asks you to stop, you stop.</li>'
                    '</ul>',
                ),
                (
                    'Behavior we will not accept',
                    '<ul>'
                    '<li>Harassment, intimidation, or threats, in public or in private.</li>'
                    '<li>Disparaging comments about gender, identity, sexual orientation, age, disability, appearance, '
                    'nationality, origin, language, religion, or technical experience.</li>'
                    '<li>Unwanted sexual attention, repeated advances, or sharing sexual material that nobody asked for.</li>'
                    "<li>Posting someone's private information (address, phone, personal email, documents) without permission.</li>"
                    '<li>Repeatedly interrupting a talk, channel, or event in order to shut someone down.</li>'
                    '<li>Impersonating another person or the community.</li>'
                    '</ul>',
                ),
                (
                    'Where this applies',
                    "<p>This code applies to PyVE's online channels (the site, email, social accounts, chats, and any "
                    "group we use in the community's name) and to in-person or online events we organize. It also "
                    'applies when someone represents PyVE in another space.</p>',
                ),
                (
                    'How to report',
                    '<p>If you see or go through something that should not happen, write to us. You do not need a '
                    'perfect case file to report it.</p>'
                    '<ul>'
                    f'<li><a href="mailto:{cls.CONDUCT_EMAIL}">{cls.CONDUCT_EMAIL}</a></li>'
                    f'<li><a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a></li>'
                    '</ul>'
                    '<p>Tell us what happened, when, in which channel or event, and who was there. Links or screenshots '
                    'help when you have them. We will handle the report discreetly and we will reply.</p>'
                    '<p>If the report involves the people who read those mailboxes, say so. We will ask someone else '
                    'on the committee to look at it, so nobody decides their own case.</p>',
                ),
                (
                    'What happens after a report',
                    '<ol>'
                    '<li>We confirm that we received the message.</li>'
                    '<li>We look at what happened and listen to the people involved.</li>'
                    '<li>We choose a proportionate step: a warning, a limit on participation, or removing the person '
                    'from the channel or the event.</li>'
                    '<li>We tell the person who reported what we can say without exposing anyone.</li>'
                    '</ol>'
                    '<p>The organizing committee takes these steps, or someone the committee names for that case.</p>',
                ),
                (
                    'Attribution',
                    '<p>This draft adapts the '
                    f'<a href="{cls.COVENANT_URL}">Contributor Covenant 2.1</a> and the '
                    f'<a href="{cls.PSF_CONDUCT_URL}">Python Software Foundation code of conduct policy</a>. '
                    'The tone and the examples were adjusted for the Python Venezuela community. '
                    'It is not an official translation.</p>',
                ),
            ]
        )
        return HubPageSpec(
            model=CodeOfConductPageModel,
            spanish_title='Código de conducta (borrador)',
            english_title='Code of conduct (draft)',
            spanish_slug='codigo-de-conducta',
            english_slug='codigo-de-conducta',
            spanish_description='Borrador del código de conducta de Python Venezuela: cómo nos tratamos y cómo avisar.',
            english_description='Draft code of conduct for Python Venezuela: how we treat each other, and how to report.',
            content_field='body',
            spanish_content=spanish,
            english_content=english,
            draft=True,
        )

    @classmethod
    def contribute_page(cls) -> HubPageSpec:
        """Maneras de sumarse: charlas, eventos, textos y el repositorio del sitio."""
        spanish = cls.sections(
            parts=[
                (
                    'Súmate',
                    '<p>No hace falta ser experto ni vivir en una ciudad en particular. Puedes empezar por '
                    f'suscribirte en <a href="{cls.SITE_URL}">python.org.ve</a>, seguir a '
                    f'<a href="{cls.X_URL}">@PyVEOficial</a> y presentarte. Cuéntanos en qué andas y qué te gustaría ver.</p>',
                ),
                (
                    'Proponer una charla',
                    '<p>Si quieres hablar en un evento de PyVE, escribe a '
                    f'<a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a> con:</p>'
                    '<ul>'
                    '<li>el título;</li>'
                    '<li>un párrafo de qué vas a contar;</li>'
                    '<li>la duración aproximada;</li>'
                    '<li>si la das en español o en inglés;</li>'
                    '<li>si necesitas apoyo para prepararla.</li>'
                    '</ul>'
                    '<p>No pedimos un currículum. Pedimos un tema que le sirva a alguien más. '
                    'Si es tu primera charla, dilo: podemos ayudarte a ensayar.</p>',
                ),
                (
                    'Proponer un evento',
                    '<p>Una meetup, un taller, un PyDay en tu ciudad o una sesión en línea. Escríbenos con la ciudad '
                    'o el canal, una fecha tentativa, a quién va dirigido y qué ayuda necesitas: difusión, '
                    'código de conducta, registro o contactos. No tienes que llegar con todo armado.</p>',
                ),
                (
                    'Contribuir contenido',
                    '<p>Artículos, tutoriales, notas de un evento, traducciones. El blog vive en este sitio. '
                    f'Escribe a <a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a> o abre la conversación en el '
                    'repositorio. Si el cambio es de texto y no de código, a veces es más directo escribirle al equipo '
                    'y editarlo en Wagtail.</p>',
                ),
                (
                    'Contribuir al sitio',
                    f'<p>El código está en <a href="{cls.REPOSITORY_URL}">{cls.REPOSITORY_URL}</a>. '
                    'Es un proyecto Django y Wagtail.</p>'
                    '<ol>'
                    '<li>Abre un issue o un pull request.</li>'
                    '<li>Cuéntanos qué problema resuelve.</li>'
                    '<li>Si tocas textos visibles, escribe primero en español y deja la versión en inglés.</li>'
                    '<li>Corre las pruebas antes de pedir revisión.</li>'
                    '</ol>'
                    '<p>Las páginas de la comunidad se editan en Wagtail después de correr '
                    'setup_hub_pages. El comando no pisa un texto que ya exista.</p>',
                ),
            ]
        )
        english = cls.sections(
            parts=[
                (
                    'Join in',
                    '<p>You do not need to be an expert, and you do not need to live in a particular city. Start by '
                    f'subscribing at <a href="{cls.SITE_URL}">python.org.ve</a>, following '
                    f'<a href="{cls.X_URL}">@PyVEOficial</a>, and introducing yourself. Tell us what you are working on '
                    'and what you would like to see.</p>',
                ),
                (
                    'Offer a talk',
                    '<p>To speak at a PyVE event, write to '
                    f'<a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a> with:</p>'
                    '<ul>'
                    '<li>the title;</li>'
                    '<li>a paragraph on what you will cover;</li>'
                    '<li>a rough length;</li>'
                    '<li>whether you will give it in Spanish or English;</li>'
                    '<li>whether you want help preparing it.</li>'
                    '</ul>'
                    '<p>We do not ask for a résumé. We ask for a topic that is useful to someone else. '
                    'If this is your first talk, say so: we can help you rehearse.</p>',
                ),
                (
                    'Propose an event',
                    '<p>A meetup, a workshop, a PyDay in your city, or an online session. Write with the city or the '
                    'channel, a tentative date, who it is for, and what help you need: promotion, the code of conduct, '
                    'registration, or contacts. You do not have to arrive with everything finished.</p>',
                ),
                (
                    'Contribute content',
                    '<p>Articles, tutorials, event notes, translations. The blog lives on this site. Write to '
                    f'<a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a> or open the conversation in the '
                    'repository. When the change is words rather than code, it is often faster to write to the team '
                    'and edit the page in Wagtail.</p>',
                ),
                (
                    'Contribute to the site',
                    f'<p>The code is at <a href="{cls.REPOSITORY_URL}">{cls.REPOSITORY_URL}</a>. '
                    'The project uses Django and Wagtail.</p>'
                    '<ol>'
                    '<li>Open an issue or a pull request.</li>'
                    '<li>Say which problem it solves.</li>'
                    '<li>If you touch visible text, write Spanish first and include the English version.</li>'
                    '<li>Run the tests before you ask for review.</li>'
                    '</ol>'
                    '<p>Community pages are edited in Wagtail after setup_hub_pages runs. '
                    'The command does not overwrite text that is already there.</p>',
                ),
            ]
        )
        return HubPageSpec(
            model=ContributePageModel,
            spanish_title='Cómo participar',
            english_title='Get involved',
            spanish_slug='como-contribuir',
            english_slug='como-contribuir',
            spanish_description='Cómo proponer charlas, eventos y contenido, y cómo ayudar con el sitio.',
            english_description='How to offer talks, events, and writing, and how to help with the site.',
            content_field='body',
            spanish_content=spanish,
            english_content=english,
        )

    @classmethod
    def governance_page(cls) -> HubPageSpec:
        """Un borrador de cómo se deciden las cosas mientras se arma el primer comité."""
        spanish = cls.sections(
            parts=[
                (
                    'Este texto es un BORRADOR',
                    '<p><strong>BORRADOR.</strong> Aquí describimos cómo queremos organizarnos mientras armamos el '
                    'primer comité. No es un estatuto cerrado. Cuando el comité empiece a funcionar, esta página se actualiza.</p>',
                ),
                (
                    'La comunidad',
                    '<p>PyVE es una comunidad abierta. La Fundación Python de Venezuela, fundada el 2 de febrero de 2015, '
                    'es parte de esa historia. El sitio python.org.ve, retomado en 2026 por Miguel Sanda, es hoy el '
                    'punto de encuentro público.</p>',
                ),
                (
                    'Comité organizador',
                    '<p>El 17 de agosto de 2026 se abrió una convocatoria para el primer Comité Organizador de PyVE. '
                    'Está dirigida a venezolanos, vivan donde vivan, con más de cinco años de experiencia en Python '
                    'o con experiencia liderando proyectos donde Python es la herramienta principal. Las postulaciones '
                    f'se envían a <a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a>. '
                    f'El anuncio está en <a href="{cls.OPEN_CALL_URL}">el blog</a>.</p>'
                    '<p>Hasta que el comité quede formado y publique su forma de trabajo, las decisiones del día a día '
                    f'del sitio las lleva Miguel Sanda, como contacto principal '
                    f'(<a href="mailto:{cls.CONTACT_EMAIL}">{cls.CONTACT_EMAIL}</a>).</p>',
                ),
                (
                    'Roles',
                    '<p>El comité va a cubrir, por lo menos, estos roles. Una misma persona puede asumir más de uno al principio. '
                    'Cuando estén confirmados, se publican en la página de organizadores.</p>'
                    '<ul>'
                    '<li>Coordinación general.</li>'
                    '<li>Eventos.</li>'
                    '<li>Contenido y comunicaciones.</li>'
                    '<li>Código de conducta.</li>'
                    '<li>Comunidad y bienvenida a gente nueva.</li>'
                    '</ul>',
                ),
                (
                    'Cómo se deciden las cosas',
                    '<ul>'
                    '<li>Los temas abiertos se conversan en público: en el blog, en los canales de la comunidad o en un issue del repositorio.</li>'
                    '<li>El comité busca acuerdo. Si no hay acuerdo y hay que avanzar, decide por mayoría de quienes están activos en ese tema.</li>'
                    '<li>Las decisiones que afectan el código de conducta, los datos de las personas o el dinero se anotan por escrito y se publican.</li>'
                    f'<li>Cualquier persona de la comunidad puede pedir que se revise una decisión, por correo a <a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a>.</li>'
                    '</ul>',
                ),
            ]
        )
        english = cls.sections(
            parts=[
                (
                    'This text is a DRAFT',
                    '<p><strong>DRAFT.</strong> This page describes how we want to organize ourselves while the first '
                    'committee comes together. It is not a closed charter. When the committee starts working, this page gets updated.</p>',
                ),
                (
                    'The community',
                    '<p>PyVE is an open community. The Fundación Python de Venezuela, founded on 2 February 2015, is part '
                    'of that history. The python.org.ve site, revived in 2026 by Miguel Sanda, is the public meeting point today.</p>',
                ),
                (
                    'Organizing committee',
                    "<p>On 17 August 2026 an open call went out for PyVE's first organizing committee. It is for "
                    'Venezuelans, wherever they live, with more than five years of Python experience or with experience '
                    'leading projects where Python is the main tool. Applications go to '
                    f'<a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a>. '
                    f'The announcement is <a href="{cls.OPEN_CALL_URL}">on the blog</a>.</p>'
                    '<p>Until the committee is formed and publishes how it works, day-to-day decisions about the site '
                    f'sit with Miguel Sanda, the main contact '
                    f'(<a href="mailto:{cls.CONTACT_EMAIL}">{cls.CONTACT_EMAIL}</a>).</p>',
                ),
                (
                    'Roles',
                    '<p>The committee will cover at least these roles. One person may hold more than one at the start. '
                    'Confirmed roles are published on the organizers page.</p>'
                    '<ul>'
                    '<li>General coordination.</li>'
                    '<li>Events.</li>'
                    '<li>Content and communications.</li>'
                    '<li>Code of conduct.</li>'
                    '<li>Community and welcoming newcomers.</li>'
                    '</ul>',
                ),
                (
                    'How decisions are made',
                    '<ul>'
                    '<li>Open topics are discussed in public: on the blog, in community channels, or in a repository issue.</li>'
                    '<li>The committee looks for agreement. If there is no agreement and a choice still has to be made, the people active on that topic decide by majority.</li>'
                    '<li>Decisions that affect the code of conduct, personal data, or money are written down and published.</li>'
                    f'<li>Anyone in the community can ask for a decision to be reviewed by writing to <a href="mailto:{cls.ADMIN_EMAIL}">{cls.ADMIN_EMAIL}</a>.</li>'
                    '</ul>',
                ),
            ]
        )
        return HubPageSpec(
            model=GovernancePageModel,
            spanish_title='Gobernanza (borrador)',
            english_title='Governance (draft)',
            spanish_slug='gobernanza',
            english_slug='gobernanza',
            spanish_description='Borrador de cómo se organiza PyVE y cómo se toman las decisiones.',
            english_description='Draft of how PyVE is organized and how decisions are made.',
            content_field='body',
            spanish_content=spanish,
            english_content=english,
            draft=True,
        )

    @classmethod
    def events_page(cls) -> HubPageSpec:
        """La página que lista. Cada evento se crea aparte."""
        spanish = (
            '<p>Encuentros de la comunidad, los que vienen y los que ya pasaron. '
            'Las fechas históricas que tenemos claras están publicadas aquí. '
            'Si vas a proponer uno nuevo, mira <a href="/como-contribuir/">Cómo participar</a>.</p>'
        )
        english = (
            '<p>Community gatherings, upcoming and past. Historical dates we can stand behind are published here. '
            'To propose a new one, see <a href="/en/como-contribuir/">Get involved</a>.</p>'
        )
        return HubPageSpec(
            model=EventIndexPageModel,
            spanish_title='Eventos',
            english_title='Events',
            spanish_slug='eventos',
            english_slug='eventos',
            spanish_description='Eventos de Python Venezuela, próximos y pasados.',
            english_description='Python Venezuela events, upcoming and past.',
            content_field='intro',
            spanish_content=spanish,
            english_content=english,
        )

    @classmethod
    def organizers_page(cls) -> HubPageSpec:
        """Introducción corta del directorio. La gente vive en el fragmento de organizador."""
        spanish = (
            '<p>Personas que hoy ayudan a mover PyVE. Los roles del comité se publican aquí cuando estén confirmados. '
            'Mientras tanto, el contacto principal es Miguel Sanda.</p>'
        )
        english = (
            '<p>People who currently help run PyVE. Committee roles are published here once they are confirmed. '
            'Until then, Miguel Sanda is the main contact.</p>'
        )
        return HubPageSpec(
            model=OrganizersPageModel,
            spanish_title='Organizadores',
            english_title='Organizers',
            spanish_slug='organizadores',
            english_slug='organizadores',
            spanish_description='Directorio de quienes organizan Python Venezuela.',
            english_description='Directory of the people organizing Python Venezuela.',
            content_field='intro',
            spanish_content=spanish,
            english_content=english,
        )

    @classmethod
    def resources_page(cls) -> HubPageSpec:
        """Enlaces por categoría para aprender, para la región y para trabajar en el sitio."""
        return HubPageSpec(
            model=ResourcesPageModel,
            spanish_title='Recursos',
            english_title='Resources',
            spanish_slug='recursos',
            english_slug='recursos',
            spanish_description='Materiales para aprender Python y enlaces de la comunidad.',
            english_description='Materials for learning Python and links from the community.',
            content_field='body',
            spanish_content=cls.resource_body(language=cls.SPANISH),
            english_content=cls.resource_body(language=cls.ENGLISH),
            spanish_intro=(
                '<p>Enlaces para aprender, para seguir a la comunidad y para trabajar en el sitio. '
                f'Si tienes un recurso que sirva, <a href="mailto:{cls.ADMIN_EMAIL}">cuéntanos</a>.</p>'
            ),
            english_intro=(
                '<p>Links for learning, for following the community, and for working on the site. '
                f'If a resource would help, <a href="mailto:{cls.ADMIN_EMAIL}">tell us</a>.</p>'
            ),
        )

    @classmethod
    def resource_body(cls, language: str) -> list[tuple[str, object]]:
        """Devuelve los bloques de enlaces por categoría para la página de recursos."""
        categories = cls.spanish_resources() if language == cls.SPANISH else cls.english_resources()
        return [('category', category) for category in categories]

    @classmethod
    def spanish_resources(cls) -> list[dict[str, object]]:
        """Categorías de recursos escritas en español."""
        return [
            {
                'heading': 'Aprender Python',
                'introduction': 'Documentación oficial para empezar o para volver a lo básico.',
                'links': [
                    {
                        'title': 'Tutorial de Python en español',
                        'url': 'https://docs.python.org/es/3/tutorial/',
                        'description': 'El tutorial oficial, en español.',
                    },
                    {
                        'title': 'Documentación de Python',
                        'url': 'https://docs.python.org/3/',
                        'description': 'La referencia del lenguaje.',
                    },
                    {
                        'title': 'Python.org',
                        'url': 'https://www.python.org/',
                        'description': 'Descargas, noticias y la comunidad global.',
                    },
                ],
            },
            {
                'heading': 'Venezuela y la región',
                'introduction': 'Dónde está la comunidad y cómo seguir lo que va pasando.',
                'links': [
                    {
                        'title': 'Python Venezuela',
                        'url': cls.SITE_URL,
                        'description': 'El sitio de la comunidad.',
                    },
                    {
                        'title': 'Blog de PyVE',
                        'url': cls.BLOG_URL,
                        'description': 'Anuncios y artículos.',
                    },
                    {
                        'title': '@PyVEOficial',
                        'url': cls.X_URL,
                        'description': 'Avisos cortos y conversación del día a día.',
                    },
                ],
            },
            {
                'heading': 'Para construir cosas',
                'introduction': 'Herramientas que usamos seguido, y el código de este sitio.',
                'links': [
                    {
                        'title': 'Documentación de Django',
                        'url': 'https://docs.djangoproject.com/es/stable/',
                        'description': 'La guía de Django, con traducción al español.',
                    },
                    {
                        'title': 'Documentación de Wagtail',
                        'url': 'https://docs.wagtail.org/en/stable/',
                        'description': 'El CMS con el que está hecho python.org.ve.',
                    },
                    {
                        'title': 'Repositorio del sitio',
                        'url': cls.REPOSITORY_URL,
                        'description': 'Código, issues y pull requests.',
                    },
                    {
                        'title': 'Python Software Foundation',
                        'url': 'https://www.python.org/psf/',
                        'description': 'La fundación que sostiene el lenguaje y su código de conducta.',
                    },
                ],
            },
        ]

    @classmethod
    def english_resources(cls) -> list[dict[str, object]]:
        """Categorías de recursos escritas en inglés. Los enlaces son los mismos."""
        return [
            {
                'heading': 'Learn Python',
                'introduction': 'Official documentation for a first pass or a refresher.',
                'links': [
                    {
                        'title': 'Python tutorial in Spanish',
                        'url': 'https://docs.python.org/es/3/tutorial/',
                        'description': 'The official tutorial, in Spanish.',
                    },
                    {
                        'title': 'Python tutorial',
                        'url': 'https://docs.python.org/3/tutorial/',
                        'description': 'The official tutorial, in English.',
                    },
                    {
                        'title': 'Python documentation',
                        'url': 'https://docs.python.org/3/',
                        'description': 'The language reference.',
                    },
                    {
                        'title': 'Python.org',
                        'url': 'https://www.python.org/',
                        'description': 'Downloads, news, and the global community.',
                    },
                ],
            },
            {
                'heading': 'Venezuela and the region',
                'introduction': 'Where the community lives and how to follow what is happening.',
                'links': [
                    {
                        'title': 'Python Venezuela',
                        'url': cls.SITE_URL,
                        'description': 'The community site.',
                    },
                    {
                        'title': 'PyVE blog',
                        'url': cls.BLOG_URL,
                        'description': 'Announcements and articles.',
                    },
                    {
                        'title': '@PyVEOficial',
                        'url': cls.X_URL,
                        'description': 'Short updates and day-to-day conversation.',
                    },
                ],
            },
            {
                'heading': 'Building things',
                'introduction': 'Tools we use often, and the code for this site.',
                'links': [
                    {
                        'title': 'Django documentation',
                        'url': 'https://docs.djangoproject.com/en/stable/',
                        'description': 'The Django guides.',
                    },
                    {
                        'title': 'Django documentation in Spanish',
                        'url': 'https://docs.djangoproject.com/es/stable/',
                        'description': 'The same guides, in Spanish.',
                    },
                    {
                        'title': 'Wagtail documentation',
                        'url': 'https://docs.wagtail.org/en/stable/',
                        'description': 'The CMS python.org.ve is built with.',
                    },
                    {
                        'title': 'Site repository',
                        'url': cls.REPOSITORY_URL,
                        'description': 'Code, issues, and pull requests.',
                    },
                    {
                        'title': 'Python Software Foundation',
                        'url': 'https://www.python.org/psf/',
                        'description': 'The foundation behind the language and its code of conduct.',
                    },
                ],
            },
        ]
