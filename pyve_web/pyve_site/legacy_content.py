"""Hechos que pinta la página Legado, en español y en inglés.

Cada fecha, sede y nombre sale de una pieza que se pudo abrir: el sitio viejo
en la rama generator, el repo de materiales, un programa, una lámina o un
video de 2018. Si un usuario de GitHub no está en esa pieza, no se inventa.
"""

import re

from pyve_web.pyve_site.legacy_records import (
    LegacyEvent,
    LegacyInterview,
    LegacyLink,
    LegacyPerson,
    LegacyResource,
)


class LegacyCatalog:
    """El archivo público de PyVE, armado para un idioma de la página."""

    SPANISH = 'es'
    ENGLISH = 'en'
    REVIEWED_ON = '29 de noviembre de 2026'
    REVIEWED_ON_EN = '29 November 2026'
    # El orden importa: el nombre más largo va primero, para no partir www.python.org.ve.
    SITE_LINKS = (
        ('www.python.org.ve', 'https://www.python.org.ve/'),
        ('pyve.github.io', 'https://pyve.github.io/'),
        ('python-venezuela@googlegroups.com', 'mailto:python-venezuela@googlegroups.com'),
        ('conferences@python.org', 'mailto:conferences@python.org'),
        ('python.org.ve', 'https://www.python.org.ve/'),
    )
    SITE_PATTERN = re.compile(r'\b(?:' + '|'.join(re.escape(pair[0]) for pair in SITE_LINKS) + r')\b')
    MARKUP_PARTS = re.compile(r'(<[^>]*>)')

    CHANNEL_URL = 'https://www.youtube.com/channel/UCRwNHOZLuGxUcEXM8-0iUAA'
    VIDEO_LUIS = 'mWUzcw7Bzvg'
    VIDEO_NHOMAR = '1R2c86j8Z0o'
    VIDEO_CARLOS = 'eVb2HipUoI8'

    OLD_SITE = 'https://github.com/pyve/pyve.github.io'
    MATERIALS = 'https://github.com/pyve/materiales-eventos'
    AWESOME = 'https://github.com/pyve/awesome-pyve'
    DOCUMENTS = 'https://github.com/pyve/documentos'
    ASSETS = 'https://github.com/pyve/pyve-assets'
    PYVE_ORG = 'https://github.com/pyve'
    CURRENT_ORG = 'https://github.com/Python-Venezuela'
    MAILING_LIST = 'https://groups.google.com/g/python-venezuela'
    TELEGRAM = 'https://t.me/python_venezuela'
    X_PYTHONVE = 'https://x.com/PythonVE'
    X_PYCONVE = 'https://x.com/PyConVE'
    FACEBOOK = 'https://www.facebook.com/python.ve'
    PYCON_MAIL = 'https://mail.python.org/archives/list/conferences@python.org/thread/5ZT6Y35OECWNH6FXHPIMA3XGJFZZFIL4/'
    CARLOS_NOTE = 'https://carlosgruiz.dev/posts/entrevista-python-venezuela/'
    CARLOS_ANNOUNCEMENT = 'https://x.com/PyConVE/status/1042853438114000896'
    LUIS_ANNOUNCEMENT = 'https://x.com/PyConVE/status/1068301725621149696'

    def __init__(self, *, language: str) -> None:
        """Guarda el idioma. Cualquier código que no sea inglés se lee en español."""
        self.language = language

    @classmethod
    def for_language(cls, *, language: str) -> LegacyCatalog:
        """Devuelve el archivo en el idioma de la página de Wagtail."""
        return cls(language=language)

    def pick(self, *, spanish: str, english: str) -> str:
        """Devuelve el inglés en la página traducida, y el español en la otra."""
        if self.language == self.ENGLISH:
            return english
        return spanish

    def github_user(self, *, login: str) -> str:
        """Arma el perfil de un usuario de GitHub que sí está verificado."""
        return f'https://github.com/{login}'

    def old_site_file(self, *, path: str) -> str:
        """Enlace a un archivo del sitio viejo, en la rama generator."""
        return f'{self.OLD_SITE}/blob/generator/{path}'

    def old_site_folder(self, *, path: str) -> str:
        """Enlace a una carpeta del sitio viejo, en la rama generator."""
        return f'{self.OLD_SITE}/tree/generator/{path}'

    def materials_folder(self, *, folder: str) -> str:
        """Enlace a una carpeta de evento en materiales-eventos."""
        return f'{self.MATERIALS}/tree/master/{folder}'

    def link(self, *, spanish: str, english: str, url: str) -> LegacyLink:
        """Arma un enlace con la etiqueta en el idioma de la página."""
        return LegacyLink(label=self.pick(spanish=spanish, english=english), url=url)

    @classmethod
    def tag_name(cls, *, markup: str) -> str:
        """Devuelve el nombre de una etiqueta, en minúscula, con la barra si cierra."""
        body = markup[1:-1].strip()
        if not body:
            return ''
        return body.split(maxsplit=1)[0].lower()

    @classmethod
    def href_for(cls, *, label: str) -> str:
        """Devuelve la dirección del sitio o del correo que el texto nombra."""
        for name, href in cls.SITE_LINKS:
            if name == label:
                return href
        return ''

    @classmethod
    def site_link(cls, match: re.Match[str]) -> str:
        """Arma el enlace de un sitio o un correo que el texto ya nombra."""
        label = match.group(0)
        href = cls.href_for(label=label)
        if href.startswith('mailto:'):
            return f'<a class="text-link" href="{href}">{label}</a>'
        return f'<a class="text-link" href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'

    @classmethod
    def link_known_sites(cls, *, text: str) -> str:
        """Pone enlace a los sitios y correos sueltos, sin tocar un enlace que ya existe.

        python.info.ve no está en la lista, así que se queda como texto. El nombre
        más largo se reconoce primero, para que www.python.org.ve no se parta.
        """
        pieces = cls.MARKUP_PARTS.split(text)
        inside_anchor = False
        built: list[str] = []
        for piece in pieces:
            if piece.startswith('<') and piece.endswith('>'):
                built.append(piece)
                name = cls.tag_name(markup=piece)
                if name == 'a':
                    inside_anchor = True
                elif name == '/a':
                    inside_anchor = False
                continue
            if inside_anchor or not piece:
                built.append(piece)
                continue
            built.append(cls.SITE_PATTERN.sub(cls.site_link, piece))
        return ''.join(built)

    def intro_paragraphs(self) -> list[str]:
        """Los tres párrafos de la introducción, sin HTML."""
        return [
            self.pick(
                spanish=(
                    'Esta página junta y ordena el trabajo que la comunidad de Python Venezuela ya había hecho: '
                    'el sitio, los eventos, los repositorios y los canales. No arranca de cero. Sigue el hilo de '
                    'la gente que construyó PyVE.'
                ),
                english=(
                    'This page gathers and organizes work the Python Venezuela community had already done: '
                    'the site, the events, the repositories, and the channels. It does not start from zero. '
                    'It keeps the thread of the people who built PyVE.'
                ),
            ),
            self.pick(
                spanish=(
                    'El archivo vive en la organización pyve, en GitHub, y en los espacios que la comunidad usó '
                    'durante años. Aquí queda con el crédito al lado de cada pieza, para que se pueda leer y no se pierda.'
                ),
                english=(
                    'The archive lives in the pyve organization on GitHub and in the spaces the community used '
                    'for years. It is kept here with credit next to each piece, so it can be read and does not get lost.'
                ),
            ),
            self.pick(
                spanish=(
                    'La página de la fundación del sitio viejo dice que la Fundación Python de Venezuela se creó '
                    'el 2 de febrero de 2015. El sitio público de hoy es www.python.org.ve. Esta página abre ese '
                    'archivo y deja el capítulo que sigue en manos de quien se sume a continuarlo.'
                ),
                english=(
                    'The foundation page on the old site says the Fundación Python de Venezuela was created on '
                    '2 February 2015. Today’s public site is www.python.org.ve. This page opens that archive and '
                    'leaves the next chapter with the people who join to continue it.'
                ),
            ),
        ]

    def intro_html(self) -> str:
        """La introducción como párrafos, para el campo editable de la página."""
        return ''.join(f'<p>{paragraph}</p>' for paragraph in self.intro_paragraphs())

    def interviews_note(self) -> str:
        """La nota que acompaña a las tres entrevistas y al canal."""
        return self.pick(
            spanish=(
                'En 2018 el canal de YouTube de la Fundación Python Venezuela publicó estas entrevistas. '
                'La cabecera dice 9 videos; la lista pública de subidas muestra 4, entre el 20 de septiembre '
                'y el 30 de noviembre de 2018. El cuarto es una transmisión que el reproductor reporta offline '
                'y no entra como entrevista. Después de esas semanas el canal no volvió a subir videos.'
            ),
            english=(
                'In 2018 the Fundación Python Venezuela YouTube channel published these interviews. '
                'The header says 9 videos; the public uploads list shows 4, between 20 September and '
                '30 November 2018. The fourth is a stream the player reports as offline, so it is not listed '
                'as an interview. After those weeks the channel did not upload again.'
            ),
        )

    def events_note(self) -> str:
        """De dónde salen las fechas, las sedes y los nombres de esta sección."""
        return self.pick(
            spanish=(
                'Las fechas, las sedes y los nombres salen del sitio viejo, de materiales-eventos o del correo '
                'de PyConVE 2012. Si un dato no está en esas piezas, no se completa.'
            ),
            english=(
                'Dates, venues, and names come from the old site, from materiales-eventos, or from the PyConVE 2012 '
                'email. If a detail is not in those pieces, it is left out.'
            ),
        )

    def resources_note(self) -> str:
        """Cómo se escogieron los repos y los canales que sí se enlazan."""
        return self.pick(
            spanish=(
                'Entran el archivo de la organización pyve, los repos que todavía se pueden abrir y los canales '
                'que respondieron en la revisión del 29 de noviembre de 2026. Lo que no se pudo verificar no se '
                'presenta como canal oficial vigente.'
            ),
            english=(
                'This section links the pyve organization archive, the repos that can still be opened, and the '
                'channels that answered on the 29 November 2026 review. What could not be verified is not presented '
                'as a current official channel.'
            ),
        )

    def people_note(self) -> str:
        """La regla con la que una persona entra en la cuadrícula."""
        return self.pick(
            spanish=(
                'Cada persona está aquí por una pieza concreta: una entrevista de 2018, un archivo que escribió '
                'o un programa de evento que la nombra. Un commit suelto, sin un aporte que se pueda señalar, no alcanza.'
            ),
            english=(
                'Each person is here because of a concrete piece: a 2018 interview, a file they wrote, or an event '
                'program that names them. A stray commit, with no contribution you can point to, is not enough.'
            ),
        )

    def interviews(self) -> list[LegacyInterview]:
        """Las tres entrevistas de 2018, con el crédito de quien aparece."""
        return [
            self.interview(
                name='Luis Alberto Santana',
                login='jackboot7',
                video_id=self.VIDEO_LUIS,
                spanish_credit=(
                    'Entrevistado el 30 de noviembre de 2018. Ese día @PyConVE publicó la entrevista. '
                    'La descripción del video no nombra a quien entrevista.'
                ),
                english_credit=(
                    'Interviewed on 30 November 2018. @PyConVE posted the interview that day. '
                    'The video description does not name the interviewer.'
                ),
                spanish_title='Entrevista a Luis Alberto Santana, Python Venezuela, 2018',
                english_title='Interview with Luis Alberto Santana, Python Venezuela, 2018',
                sources=[
                    self.link(
                        spanish='Publicación de @PyConVE de ese día',
                        english='@PyConVE post from that day',
                        url=self.LUIS_ANNOUNCEMENT,
                    ),
                ],
            ),
            self.interview(
                name='Nhomar Hernández',
                login='nhomar',
                video_id=self.VIDEO_NHOMAR,
                spanish_credit=(
                    'Entrevistado el 8 de octubre de 2018. La descripción del video no nombra a quien entrevista.'
                ),
                english_credit=('Interviewed on 8 October 2018. The video description does not name the interviewer.'),
                spanish_title='Entrevista a Nhomar Hernández, Python Venezuela, 2018',
                english_title='Interview with Nhomar Hernández, Python Venezuela, 2018',
            ),
            self.interview(
                name='Carlos Gustavo Ruiz',
                login='carlosgruiz-dev',
                video_id=self.VIDEO_CARLOS,
                spanish_credit=(
                    'Entrevistado el 21 de septiembre de 2018. Lo entrevistó Jesús Gómez. Lo sostienen la nota '
                    'que Carlos publicó ese mismo día y el anuncio de @PyConVE de esa tarde.'
                ),
                english_credit=(
                    'Interviewed on 21 September 2018. Jesús Gómez interviewed him. Carlos’s note from that same '
                    'day and the @PyConVE announcement that afternoon are the record.'
                ),
                spanish_title='Entrevista a Carlos Gustavo Ruiz, Python Venezuela, 2018',
                english_title='Interview with Carlos Gustavo Ruiz, Python Venezuela, 2018',
                sources=[
                    self.link(
                        spanish='Nota de Carlos del mismo día',
                        english='Carlos’s note from that day',
                        url=self.CARLOS_NOTE,
                    ),
                    self.link(
                        spanish='Anuncio de @PyConVE',
                        english='@PyConVE announcement',
                        url=self.CARLOS_ANNOUNCEMENT,
                    ),
                ],
            ),
        ]

    def interview(
        self,
        *,
        name: str,
        login: str,
        video_id: str,
        spanish_credit: str,
        english_credit: str,
        spanish_title: str,
        english_title: str,
        sources: list[LegacyLink] | None = None,
    ) -> LegacyInterview:
        """Arma una entrevista con el perfil verificado y el crédito de este idioma."""
        return LegacyInterview(
            name=name,
            github_login=login,
            github_url=self.github_user(login=login),
            video_id=video_id,
            credit=self.pick(spanish=spanish_credit, english=english_credit),
            frame_title=self.pick(spanish=spanish_title, english=english_title),
            sources=sources or [],
        )

    def events(self) -> list[LegacyEvent]:
        """Los eventos pasados que el archivo sí documenta, del más viejo al más nuevo."""
        return [
            self.event_encuentro_2008(),
            self.event_pyconve_2012(),
            self.event_pyday_maracay_2013(),
            self.event_pytatuy_2013(),
            self.event_ploneday_2013(),
            self.event_pytatuy_2016(),
            self.event_pyday_caracas_2016(),
            self.event_pytatuy_2019(),
        ]

    def event_encuentro_2008(self) -> LegacyEvent:
        """La galería de 2008. Los títulos de las fotos son solo nombres de pila."""
        return LegacyEvent(
            title=self.pick(spanish='1er Encuentro Python 2008', english='1st Python Gathering 2008'),
            when='2008',
            where='',
            summary=self.pick(
                spanish=(
                    'El sitio viejo guarda una galería de 13 fotos, enlazada desde la página de comunidad. '
                    'Los títulos son nombres de pila: Carlos, Carolina, Nerissa, Francisco, Milton y Roberto. '
                    'Con eso no se completa un apellido ni un usuario de GitHub.'
                ),
                english=(
                    'The old site keeps a gallery of 13 photos, linked from the community page. The titles are '
                    'first names only: Carlos, Carolina, Nerissa, Francisco, Milton, and Roberto. That is not '
                    'enough for a surname or a GitHub login.'
                ),
            ),
            links=[
                self.link(
                    spanish='Galería en el sitio viejo',
                    english='Gallery on the old site',
                    url=self.old_site_folder(path='assets/img/encuentro_python_2008'),
                ),
            ],
        )

    def event_pyconve_2012(self) -> LegacyEvent:
        """PyConVE 2012, con la fecha y la sede del correo a python.org."""
        return LegacyEvent(
            title='PyConVE 2012',
            when=self.pick(spanish='1 al 3 de noviembre de 2012', english='1–3 November 2012'),
            where=self.pick(
                spanish='Universidad Católica Andrés Bello (UCAB)',
                english='Universidad Católica Andrés Bello (UCAB)',
            ),
            summary=self.pick(
                spanish=(
                    'La fecha y la sede están en el correo que Israel Fermín Montilla envió el 30 de julio de 2012 '
                    'a conferences@python.org. En marzo de 2013 agregó la página de ese PyConVE en el sitio viejo. '
                    'Las fotos están en materiales-eventos, carpeta 20121101-PyConVe, subidas el 2 de mayo de 2016 '
                    'por Carlos Gustavo Ruiz.'
                ),
                english=(
                    'The date and the venue are in the email Israel Fermín Montilla sent to conferences@python.org '
                    'on 30 July 2012. In March 2013 he added that PyConVE page to the old site. The photos are in '
                    'materiales-eventos, folder 20121101-PyConVe, uploaded on 2 May 2016 by Carlos Gustavo Ruiz.'
                ),
            ),
            links=[
                self.link(
                    spanish='Correo a conferences@python.org',
                    english='Email to conferences@python.org',
                    url=self.PYCON_MAIL,
                ),
                self.link(
                    spanish='Fotos en materiales-eventos',
                    english='Photos in materiales-eventos',
                    url=self.materials_folder(folder='20121101-PyConVe'),
                ),
            ],
        )

    def event_pyday_maracay_2013(self) -> LegacyEvent:
        """El PyDay Maracay de la lámina de Jesús Gómez. La sede no está en el archivo."""
        return LegacyEvent(
            title=self.pick(spanish='PyDay Maracay 2013', english='PyDay Maracay 2013'),
            when=self.pick(spanish='23 de noviembre de 2013', english='23 November 2013'),
            where='',
            summary=self.pick(
                spanish=(
                    'La carpeta 20131123-PyDay-Maracay guarda la presentación «Todos deberían programar». '
                    'La lámina está fechada en el PyDay Maracay de ese día y dice «Lic. Jesús Gómez». El commit '
                    'del 1 de diciembre de 2013 es suyo. Carlos Gustavo Ruiz creó el repositorio el 27 de noviembre '
                    'de 2013 y subió las direcciones de cinco videos. Esos videos siguen en línea y los publicó '
                    'el canal Luis Marin Guitar; el repo no les pone un ponente. La sede no figura en el material.'
                ),
                english=(
                    'Folder 20131123-PyDay-Maracay holds the talk “Todos deberían programar”. The slide is dated '
                    'PyDay Maracay, that day, and it says “Lic. Jesús Gómez”. The commit of 1 December 2013 is his. '
                    'Carlos Gustavo Ruiz created the repository on 27 November 2013 and uploaded links to five videos. '
                    'Those videos are still online and were published by the Luis Marin Guitar channel; the repo does '
                    'not name a speaker for them. The venue is not in the material.'
                ),
            ),
            links=[
                self.link(
                    spanish='Carpeta del PyDay Maracay',
                    english='PyDay Maracay folder',
                    url=self.materials_folder(folder='20131123-PyDay-Maracay'),
                ),
            ],
        )

    def event_pytatuy_2013(self) -> LegacyEvent:
        """PyTatuy 2013, con la sede que escribió el propio sitio del evento."""
        return LegacyEvent(
            title=self.pick(spanish='PyTatuy 2013', english='PyTatuy 2013'),
            when=self.pick(spanish='23 de noviembre de 2013', english='23 November 2013'),
            where=self.pick(
                spanish='Colegio Universitario Hotel Escuela de Los Andes Venezolanos, Mérida',
                english='Colegio Universitario Hotel Escuela de Los Andes Venezolanos, Mérida',
            ),
            summary=self.pick(
                spanish=(
                    'En el sitio figura como Día Python de Mérida. Francisco Palm metió ese sitio en el repositorio '
                    'el 21 de noviembre de 2013. La página está en assets/eventos/pytatuy2013/index.html.'
                ),
                english=(
                    'The site calls it Día Python de Mérida. Francisco Palm added that site to the repository on '
                    '21 November 2013. The page is assets/eventos/pytatuy2013/index.html.'
                ),
            ),
            links=[
                self.link(
                    spanish='Sitio de PyTatuy 2013',
                    english='PyTatuy 2013 site',
                    url=self.old_site_file(path='assets/eventos/pytatuy2013/index.html'),
                ),
            ],
        )

    def event_ploneday_2013(self) -> LegacyEvent:
        """El Día de Plone 2013. La sede más precisa que da el archivo es Caracas."""
        return LegacyEvent(
            title=self.pick(spanish='Día de Plone 2013', english='Plone Day 2013'),
            when=self.pick(spanish='27 de noviembre de 2013', english='27 November 2013'),
            where='Caracas',
            summary=self.pick(
                spanish=(
                    'Leonardo Caballero agregó la sección del Día de Plone en Venezuela 2013 en el sitio viejo, '
                    'en octubre y noviembre de 2013. El 28 de noviembre subió las fotos del PloneDay Caracas a la '
                    'carpeta 20131127-PloneDay-Caracas. La fecha es la de esa carpeta. También está el PDF '
                    'persistencia-de-datos-con-zodb.pdf, subido por Carlos Gustavo Ruiz. El PDF no soltó texto '
                    'buscable, así que no se le pone autor de la charla más allá de quien lo subió.'
                ),
                english=(
                    'Leonardo Caballero added the Día de Plone en Venezuela 2013 section to the old site in October '
                    'and November 2013. On 28 November he uploaded the PloneDay Caracas photos to folder '
                    '20131127-PloneDay-Caracas. The date is the date in that folder name. The folder also has '
                    'persistencia-de-datos-con-zodb.pdf, uploaded by Carlos Gustavo Ruiz. The PDF did not yield '
                    'searchable text, so no talk author is added beyond the person who uploaded it.'
                ),
            ),
            links=[
                self.link(
                    spanish='Fotos del PloneDay Caracas',
                    english='PloneDay Caracas photos',
                    url=self.materials_folder(folder='20131127-PloneDay-Caracas'),
                ),
            ],
        )

    def event_pytatuy_2016(self) -> LegacyEvent:
        """PyTatuy 2016, con el programa del 12 de febrero y el afiche de David."""
        return LegacyEvent(
            title='PyTatuy 2016',
            when=self.pick(spanish='12 y 13 de febrero de 2016', english='12–13 February 2016'),
            where=self.pick(
                spanish='Biblioteca del CIDA, Av. Alberto Carnevali, sector La Hechicera, Mérida',
                english='CIDA Library, Av. Alberto Carnevali, sector La Hechicera, Mérida',
            ),
            summary=self.pick(
                spanish=(
                    'El programa del viernes 12 nombra a Francisco Palm («Marco de desarrollo Python» y el panel), '
                    "Flavio Percoco Premoli («IaaS beyond Infrastructure», «System Integration: OpenStack's success "
                    'story» y el panel), Ernesto Crespo («Usando Django con Docker» y el panel), Hernán Ramírez '
                    '(«API-REST con Python, frameworks para webservice» y el panel), Leonardo Caballero '
                    '(«Soluciones empresariales con Python usando Quaive y Odoo» y el panel) y Miguel Angel Rivera '
                    'Notararigo («Desarrollo de alto rendimiento con Wheezy Web»). El programa no trae usuario de '
                    'GitHub para Flavio Percoco Premoli, Ernesto Crespo ni Miguel Angel Rivera Notararigo. El sábado '
                    '13 dice «Todo el día: Taller Django» y no le pone nombre. David Hernández hizo el afiche, el '
                    'programa y las primeras cuatro presentaciones. El afiche imprime «Fundación Python de Venezuela» '
                    'y el RIF J-40540577-5. Ese RIF está en el afiche; no se contrastó con un registro. La misma '
                    'corrida del programa está en la ficha del sitio viejo.'
                ),
                english=(
                    'The Friday 12 program names Francisco Palm (“Marco de desarrollo Python” and the panel), '
                    "Flavio Percoco Premoli (“IaaS beyond Infrastructure”, “System Integration: OpenStack's success "
                    'story”, and the panel), Ernesto Crespo (“Usando Django con Docker” and the panel), Hernán Ramírez '
                    '(“API-REST con Python, frameworks para webservice” and the panel), Leonardo Caballero '
                    '(“Soluciones empresariales con Python usando Quaive y Odoo” and the panel), and Miguel Angel '
                    'Rivera Notararigo (“Desarrollo de alto rendimiento con Wheezy Web”). The program has no GitHub '
                    'login for Flavio Percoco Premoli, Ernesto Crespo, or Miguel Angel Rivera Notararigo. Saturday 13 '
                    'says “Todo el día: Taller Django” and names nobody. David Hernández made the poster, the program, '
                    'and the first four presentations. The poster prints “Fundación Python de Venezuela” and RIF '
                    'J-40540577-5. That RIF is on the poster; it was not checked against a registry. The same program '
                    'is on the old site’s event page.'
                ),
            ),
            links=[
                self.link(
                    spanish='Materiales de PyTatuy 2016',
                    english='PyTatuy 2016 materials',
                    url=self.materials_folder(folder='20160212-PyDay-Merida'),
                ),
                self.link(
                    spanish='Ficha en el sitio viejo',
                    english='Page on the old site',
                    url=self.old_site_folder(path='content/eventos/pytatuy-2016'),
                ),
            ],
        )

    def event_pyday_caracas_2016(self) -> LegacyEvent:
        """PyDay Caracas 2016, con las fichas del sitio y las presentaciones subidas."""
        return LegacyEvent(
            title='PyDay Caracas 2016',
            when=self.pick(spanish='21 y 22 de abril de 2016', english='21–22 April 2016'),
            where=self.pick(
                spanish='Facultad de Ciencias, Universidad Central de Venezuela (UCV)',
                english='Faculty of Sciences, Central University of Venezuela (UCV)',
            ),
            summary=self.pick(
                spanish=(
                    'Jesús Gómez armó las fichas en abril de 2016, en content/eventos/pyday-caracas-2016-1. '
                    'Carlos Gustavo Ruiz dio el taller de Pyramid y la charla de python-mode en vim, el 21 de abril, '
                    'y el 28 de abril subió vim-python-mode.pdf y taller-intro-pyramid.tgz. El resumen de la ficha '
                    'de vim repite por error el texto del taller de Pyramid; el título de la ficha sí es el de vim. '
                    'El 22 de abril las fichas nombran a Mariano Ramirez («Bots en Telegram y Django»), '
                    'Rafael D. Torres R. («Python y Selenium» y «Instalación y personalización de pydev en eclipse») '
                    'y Fernando Crema (taller «Machine Learning con Scikit-Learn»). Esas tres fichas no traen usuario '
                    'de GitHub.'
                ),
                english=(
                    'Jesús Gómez built the event cards in April 2016, in content/eventos/pyday-caracas-2016-1. '
                    'Carlos Gustavo Ruiz gave the Pyramid workshop and the python-mode in vim talk on 21 April, and '
                    'on 28 April he uploaded vim-python-mode.pdf and taller-intro-pyramid.tgz. The vim card’s summary '
                    'repeats the Pyramid workshop text by mistake; the card title is the vim talk. On 22 April the '
                    'cards name Mariano Ramirez (“Bots en Telegram y Django”), Rafael D. Torres R. (“Python y Selenium” '
                    'and “Instalación y personalización de pydev en eclipse”), and Fernando Crema (workshop '
                    '“Machine Learning con Scikit-Learn”). Those three cards have no GitHub login.'
                ),
            ),
            links=[
                self.link(
                    spanish='Fichas en el sitio viejo',
                    english='Cards on the old site',
                    url=self.old_site_folder(path='content/eventos/pyday-caracas-2016-1'),
                ),
                self.link(
                    spanish='Presentaciones en materiales-eventos',
                    english='Presentations in materiales-eventos',
                    url=self.materials_folder(folder='20160421-PyDay-Caracas-1'),
                ),
            ],
        )

    def event_pytatuy_2019(self) -> LegacyEvent:
        """PyTatuy 2019, con la sede y las charlas de la ficha que agregó David."""
        return LegacyEvent(
            title=self.pick(spanish='PyTatuy 2019', english='PyTatuy 2019'),
            when=self.pick(spanish='13 de septiembre de 2019', english='13 September 2019'),
            where=self.pick(
                spanish='Av. 3 entre calles 20 y 21, Torre Empresarial Gran Mundo, piso 7, oficina 7-2, Mérida',
                english='Av. 3 between calles 20 and 21, Torre Empresarial Gran Mundo, floor 7, office 7-2, Mérida',
            ),
            summary=self.pick(
                spanish=(
                    'La ficha lo llama 5to Día Python de Mérida. David Hernández la agregó el 6 de septiembre de 2019. '
                    'Ese día nombran a Leonardo Caballero («¿Qué es Plone CMS?» y «Introducción al Data Science, '
                    'Machine Learning, Deep Learning, Artificial Intelligence con Python»), Hernán Ramírez '
                    '(«Creación de proyectos Python/Django y otras especies con plantillas»), Francisco Palm '
                    '(«Cuadernos de Jupyter»), Jesús Gómez («El patrón funcional»), Leonardo Alviarez '
                    '(«Ambientes de desarrollo usando pyenv y pipenv»), Carlos Gutiérrez («Procesamiento de lenguaje '
                    'natural con Python»), Nelson Carrasquel («Automatización industrial con Python (Rackio Framework)») '
                    'y Miguel Angel Rivera Notararigo («Programar con Vim (casi) donde sea»). La ficha no trae usuario '
                    'de GitHub para Leonardo Alviarez, Carlos Gutiérrez, Nelson Carrasquel ni Miguel Angel Rivera Notararigo.'
                ),
                english=(
                    'The page calls it the 5th Día Python de Mérida. David Hernández added it on 6 September 2019. '
                    'That day it names Leonardo Caballero (“¿Qué es Plone CMS?” and “Introducción al Data Science, '
                    'Machine Learning, Deep Learning, Artificial Intelligence con Python”), Hernán Ramírez '
                    '(“Creación de proyectos Python/Django y otras especies con plantillas”), Francisco Palm '
                    '(“Cuadernos de Jupyter”), Jesús Gómez (“El patrón funcional”), Leonardo Alviarez '
                    '(“Ambientes de desarrollo usando pyenv y pipenv”), Carlos Gutiérrez (“Procesamiento de lenguaje '
                    'natural con Python”), Nelson Carrasquel (“Automatización industrial con Python (Rackio Framework)”), '
                    'and Miguel Angel Rivera Notararigo (“Programar con Vim (casi) donde sea”). The page has no GitHub '
                    'login for Leonardo Alviarez, Carlos Gutiérrez, Nelson Carrasquel, or Miguel Angel Rivera Notararigo.'
                ),
            ),
            links=[
                self.link(
                    spanish='Ficha de PyTatuy 2019',
                    english='PyTatuy 2019 page',
                    url=self.old_site_folder(path='content/eventos/pytatuy-2019'),
                ),
            ],
        )

    def resources(self) -> list[LegacyResource]:
        """Repos y canales que se pudieron abrir, con la nota de qué se verificó."""
        return [
            self.resource_pyve_org(),
            self.resource_old_site(),
            self.resource_materials(),
            self.resource_awesome(),
            self.resource_documents(),
            self.resource_assets(),
            self.resource_current_org(),
            self.resource_mailing_list(),
            self.resource_telegram(),
            self.resource_pythonve(),
            self.resource_pyconve(),
            self.resource_facebook(),
        ]

    def resource(
        self,
        *,
        spanish_kicker: str,
        english_kicker: str,
        title: str,
        spanish_note: str,
        english_note: str,
        url: str,
        spanish_label: str,
        english_label: str,
    ) -> LegacyResource:
        """Arma una ficha de recurso en el idioma de la página."""
        return LegacyResource(
            kicker=self.pick(spanish=spanish_kicker, english=english_kicker),
            title=title,
            note=self.pick(spanish=spanish_note, english=english_note),
            url=url,
            link_label=self.pick(spanish=spanish_label, english=english_label),
        )

    def resource_pyve_org(self) -> LegacyResource:
        """La organización vieja, como archivero y no como el sitio actual."""
        return self.resource(
            spanish_kicker='Archivo',
            english_kicker='Archive',
            title='pyve',
            spanish_note=(
                'La organización se creó el 4 de junio de 2012. En la revisión del 29 de noviembre de 2026 tenía '
                '30 repositorios públicos. El correo público es python-venezuela@googlegroups.com. Es el archivero: '
                'abajo se enlazan las piezas, no la cuenta en abstracto.'
            ),
            english_note=(
                'The organization was created on 4 June 2012. On the 29 November 2026 review it had 30 public '
                'repositories. The public email is python-venezuela@googlegroups.com. It is the archive: the pieces '
                'are linked below, not the account in the abstract.'
            ),
            url=self.PYVE_ORG,
            spanish_label='Abrir la organización pyve',
            english_label='Open the pyve organization',
        )

    def resource_old_site(self) -> LegacyResource:
        """El sitio de 2013 a 2019. La URL pública ya no lo muestra."""
        return self.resource(
            spanish_kicker='Sitio viejo',
            english_kicker='Old site',
            title='pyve/pyve.github.io',
            spanish_note=(
                'El sitio de la comunidad, armado con Lektor entre 2013 y 2019. Sin contar bots, son 304 commits '
                'de personas. pyve.github.io ya redirige a www.python.org.ve. El archivo se lee en la rama generator, '
                'que es la rama por defecto. Ahí están la página de la fundación, la de comunidad y las fichas de eventos.'
            ),
            english_note=(
                'The community site, built with Lektor between 2013 and 2019. Not counting bots, that is 304 commits '
                'by people. pyve.github.io already redirects to www.python.org.ve. The archive is read on the generator '
                'branch, which is the default branch. The foundation page, the community page, and the event cards are there.'
            ),
            url=self.OLD_SITE,
            spanish_label='Abrir el repositorio del sitio viejo',
            english_label='Open the old site repository',
        )

    def resource_materials(self) -> LegacyResource:
        """Fotos, afiches y presentaciones de cinco eventos."""
        return self.resource(
            spanish_kicker='Repositorio',
            english_kicker='Repository',
            title='pyve/materiales-eventos',
            spanish_note=(
                'Fotos, afiches y presentaciones. 26 commits, del 27 de noviembre de 2013 al 2 de mayo de 2016, '
                'en cinco carpetas de evento. Carlos Gustavo Ruiz lo creó y subió los videos del PyDay Maracay, '
                'la presentación de ZODB, fotos del PloneDay, las fotos del PyConVE 2012 y las primeras presentaciones '
                'del PyDay Caracas 2016.'
            ),
            english_note=(
                'Photos, posters, and presentations. 26 commits, from 27 November 2013 to 2 May 2016, in five event '
                'folders. Carlos Gustavo Ruiz created it and uploaded the PyDay Maracay video links, the ZODB '
                'presentation, PloneDay photos, the PyConVE 2012 photos, and the first PyDay Caracas 2016 presentations.'
            ),
            url=self.MATERIALS,
            spanish_label='Abrir materiales-eventos',
            english_label='Open materiales-eventos',
        )

    def resource_awesome(self) -> LegacyResource:
        """La lista curada, con quien escribió cada tramo que sí se pudo citar."""
        return self.resource(
            spanish_kicker='Repositorio',
            english_kicker='Repository',
            title='pyve/awesome-pyve',
            spanish_note=(
                'La lista de recursos, de julio de 2015 a julio de 2019. 102 commits de personas. En la revisión '
                'del 29 de noviembre de 2026 tenía 15 estrellas y 15 forks. Hernán Ramírez armó buena parte del '
                'glosario (25 commits en agosto de 2015). Carlos Gustavo Ruiz está desde el arranque (24 commits). '
                'Wil Alvarez sumó entradas y CONTRIBUTING (22 commits). Luis Alberto Santana enlazó el Django starter '
                'kit (12 commits). En 2019 Leonardo Caballero agregó Zope, CMS, Pyramid y Flask, y Jesús Gómez agregó '
                'recursos para estudiar y para pruebas de carga. Francisco Palm agregó el cómputo científico el '
                '10 de agosto de 2015.'
            ),
            english_note=(
                'The resource list, from July 2015 to July 2019. 102 commits by people. On the 29 November 2026 '
                'review it had 15 stars and 15 forks. Hernán Ramírez built much of the glossary (25 commits in '
                'August 2015). Carlos Gustavo Ruiz is there from the start (24 commits). Wil Alvarez added entries '
                'and CONTRIBUTING (22 commits). Luis Alberto Santana linked the Django starter kit (12 commits). '
                'In 2019 Leonardo Caballero added Zope, CMS, Pyramid, and Flask, and Jesús Gómez added study and '
                'load-testing resources. Francisco Palm added scientific computing on 10 August 2015.'
            ),
            url=self.AWESOME,
            spanish_label='Abrir awesome-pyve',
            english_label='Open awesome-pyve',
        )

    def resource_documents(self) -> LegacyResource:
        """Las guías del grupo. El repo es corto, y aun así se enlaza."""
        return self.resource(
            spanish_kicker='Repositorio',
            english_kicker='Repository',
            title='pyve/documentos',
            spanish_note=(
                'Guías del grupo: etiqueta de la lista, ofertas de empleo, una minuta de un hangout de enero de 2016 '
                'y una carta modelo de PyDay. Son 19 commits entre el 8 de septiembre de 2014 y el 9 de noviembre de 2017. '
                'Carlos Gustavo Ruiz creó el repositorio y escribió esas guías. Hernán Ramírez escribió '
                'como-responder-una-oferta-de-empleo.md el 24 de octubre de 2015.'
            ),
            english_note=(
                'Group guides: list etiquette, job posts, notes from a January 2016 hangout, and a sample PyDay letter. '
                'That is 19 commits between 8 September 2014 and 9 November 2017. Carlos Gustavo Ruiz created the '
                'repository and wrote those guides. Hernán Ramírez wrote como-responder-una-oferta-de-empleo.md on '
                '24 October 2015.'
            ),
            url=self.DOCUMENTS,
            spanish_label='Abrir documentos',
            english_label='Open documentos',
        )

    def resource_assets(self) -> LegacyResource:
        """Los logos. El README le atribuye el dibujo a Francisco Palm."""
        return self.resource(
            spanish_kicker='Repositorio',
            english_kicker='Repository',
            title='pyve/pyve-assets',
            spanish_note=(
                'Seis commits de Leonardo Caballero, el 8 y el 9 de octubre de 2019: logos de la comunidad, de Mérida, '
                'de GitHub y de YouTube. El README del repo dice que el logo lo creó Francisco Palm.'
            ),
            english_note=(
                'Six commits by Leonardo Caballero, on 8 and 9 October 2019: logos for the community, Mérida, GitHub, '
                'and YouTube. The repository README says Francisco Palm created the logo.'
            ),
            url=self.ASSETS,
            spanish_label='Abrir pyve-assets',
            english_label='Open pyve-assets',
        )

    def resource_current_org(self) -> LegacyResource:
        """La organización con la que sigue este sitio. No es el archivo de pyve."""
        return self.resource(
            spanish_kicker='Sitio actual',
            english_kicker='Current site',
            title='Python-Venezuela',
            spanish_note=(
                'La organización de GitHub con la que sigue el sitio actual, www.python.org.ve. Es otra cuenta, '
                'distinta del archivo pyve.'
            ),
            english_note=(
                'The GitHub organization the current site runs under, www.python.org.ve. It is a different account '
                'from the pyve archive.'
            ),
            url=self.CURRENT_ORG,
            spanish_label='Abrir Python-Venezuela',
            english_label='Open Python-Venezuela',
        )

    def resource_mailing_list(self) -> LegacyResource:
        """La lista de Google, contada en conversaciones y no en mensajes sueltos."""
        return self.resource(
            spanish_kicker='Archivo histórico',
            english_kicker='Historical archive',
            title='python-venezuela',
            spanish_note=(
                'La lista de correo. El índice público, en la revisión del 29 de noviembre de 2026, lista 861 '
                'conversaciones, del 25 de marzo de 2013 al 21 de agosto de 2024. Son conversaciones del listado, '
                'no un conteo de mensajes sueltos dentro de cada hilo. No se le acredita la autoría a una persona.'
            ),
            english_note=(
                'The mailing list. The public index, on the 29 November 2026 review, lists 861 conversations, from '
                '25 March 2013 to 21 August 2024. Those are conversations in the index, not a count of individual '
                'messages inside each thread. No person is credited as its author.'
            ),
            url=self.MAILING_LIST,
            spanish_label='Abrir la lista',
            english_label='Open the list',
        )

    def resource_telegram(self) -> LegacyResource:
        """El grupo de Telegram, con el número de la vista pública de esa revisión."""
        return self.resource(
            spanish_kicker='Canal histórico',
            english_kicker='Historical channel',
            title='Telegram · python_venezuela',
            spanish_note=(
                'El grupo «Python Venezuela». La vista pública del 29 de noviembre de 2026 mostraba 299 miembros. '
                'Esa vista no trae historial de mensajes ni fecha de creación, y no muestra admins. No hay crédito '
                'de persona.'
            ),
            english_note=(
                'The “Python Venezuela” group. The public view on 29 November 2026 showed 299 members. That view has '
                'no message history and no creation date, and it does not show admins. No person is credited.'
            ),
            url=self.TELEGRAM,
            spanish_label='Abrir el grupo',
            english_label='Open the group',
        )

    def resource_pythonve(self) -> LegacyResource:
        """La cuenta @PythonVE, con el arco de posts que sí se vio."""
        return self.resource(
            spanish_kicker='Canal histórico',
            english_kicker='Historical channel',
            title='X · @PythonVE',
            spanish_note=(
                'Cuenta «Python Venezuela», descrita como grupo de usuarios Python de Venezuela, en Caracas. '
                'Creada el 2 de abril de 2011. En la revisión del 29 de noviembre de 2026: 816 seguidores y 436 '
                'publicaciones. El post original más reciente que devolvió la API es del 28 de octubre de 2021. '
                'No se vio un nombre de quien la administra.'
            ),
            english_note=(
                'Account “Python Venezuela”, described as the Python users group of Venezuela, in Caracas. Created '
                'on 2 April 2011. On the 29 November 2026 review: 816 followers and 436 posts. The most recent original '
                'post the API returned is from 28 October 2021. No name was seen for who administers it.'
            ),
            url=self.X_PYTHONVE,
            spanish_label='Ver @PythonVE',
            english_label='View @PythonVE',
        )

    def resource_pyconve(self) -> LegacyResource:
        """La cuenta @PyConVE, hasta el último post original que se vio en 2018."""
        return self.resource(
            spanish_kicker='Canal histórico',
            english_kicker='Historical channel',
            title='X · @PyConVE',
            spanish_note=(
                'Cuenta «PyCon Venezuela». La descripción dice que la primera edición fue en 2012. Creada el '
                '31 de julio de 2012. En la revisión del 29 de noviembre de 2026: 583 seguidores y 2796 publicaciones. '
                'La actividad original más reciente que se vio es del 30 de noviembre de 2018. No se vio un nombre '
                'de quien la administra.'
            ),
            english_note=(
                'Account “PyCon Venezuela”. The description says the first edition was in 2012. Created on 31 July 2012. '
                'On the 29 November 2026 review: 583 followers and 2796 posts. The most recent original activity seen '
                'is from 30 November 2018. No name was seen for who administers it.'
            ),
            url=self.X_PYCONVE,
            spanish_label='Ver @PyConVE',
            english_label='View @PyConVE',
        )

    def resource_facebook(self) -> LegacyResource:
        """La página de Facebook, solo con lo que se vio sin iniciar sesión."""
        return self.resource(
            spanish_kicker='Página pública',
            english_kicker='Public page',
            title='Facebook · python.ve',
            spanish_note=(
                'La página existe y el sitio viejo la enlaza en contactos. La descripción pública hablaba de 421 '
                'seguidores. En la revisión del 29 de noviembre de 2026 el muro no se veía sin iniciar sesión, así '
                'que no se sostiene que haya seguido activa. No es un canal oficial verificado más allá de eso.'
            ),
            english_note=(
                'The page exists and the old site links it from the contacts page. The public description mentioned '
                '421 followers. On the 29 November 2026 review the wall was not visible without a session, so it is '
                'not established that the page stayed active. It is not a verified official channel beyond that.'
            ),
            url=self.FACEBOOK,
            spanish_label='Abrir la página pública',
            english_label='Open the public page',
        )

    def people(self) -> list[LegacyPerson]:
        """La cuadrícula de personas, cada una con un aporte que se puede citar."""
        return [
            self.person_carlos(),
            self.person_nhomar(),
            self.person_israel(),
            self.person_jesus(),
            self.person_luis(),
            self.person_leonardo(),
            self.person_francisco(),
            self.person_hernan(),
            self.person_sebastian(),
            self.person_wil(),
            self.person_manuel(),
            self.person_david(),
            self.person_mariano(),
            self.person_rafael(),
            self.person_fernando(),
            self.person_flavio(),
            self.person_ernesto(),
            self.person_miguel_angel(),
            self.person_leonardo_alviarez(),
            self.person_carlos_gutierrez(),
            self.person_nelson(),
        ]

    def person(
        self,
        *,
        name: str,
        spanish_role: str,
        english_role: str,
        spanish_contribution: str,
        english_contribution: str,
        login: str = '',
    ) -> LegacyPerson:
        """Arma una ficha. El perfil de GitHub entra solo si el login está verificado."""
        github_url = self.github_user(login=login) if login else ''
        return LegacyPerson(
            name=name,
            role=self.pick(spanish=spanish_role, english=english_role),
            contribution=self.pick(spanish=spanish_contribution, english=english_contribution),
            github_login=login,
            github_url=github_url,
        )

    def person_carlos(self) -> LegacyPerson:
        """Carlos Gustavo Ruiz, por el primer commit del sitio viejo."""
        return self.person(
            name='Carlos Gustavo Ruiz',
            login='carlosgruiz-dev',
            spanish_role='Sitio viejo, 2013',
            english_role='Old site, 2013',
            spanish_contribution=(
                'Primer commit del sitio viejo, «first sketch», el 24 de febrero de 2013, en pyve/pyve.github.io. '
                'El perfil que usaba entonces, atmantree, es el mismo que hoy está en carlosgruiz-dev.'
            ),
            english_contribution=(
                'First commit on the old site, “first sketch”, on 24 February 2013, in pyve/pyve.github.io. '
                'The profile he used then, atmantree, is the same one that is now carlosgruiz-dev.'
            ),
        )

    def person_nhomar(self) -> LegacyPerson:
        """Nhomar Hernández, por el bloque de commits del sitio viejo."""
        return self.person(
            name='Nhomar Hernández',
            login='nhomar',
            spanish_role='Sitio viejo, 2013–2016',
            english_role='Old site, 2013–2016',
            spanish_contribution=(
                '107 commits en pyve/pyve.github.io entre noviembre de 2013 y abril de 2016, el bloque más grande '
                'del sitio, incluido el trabajo de dominio alrededor de python.info.ve en febrero de 2016. Ese dominio '
                'no se presenta aquí como canal vigente.'
            ),
            english_contribution=(
                '107 commits on pyve/pyve.github.io between November 2013 and April 2016, the largest block on the '
                'site, including the domain work around python.info.ve in February 2016. That domain is not presented '
                'here as a current channel.'
            ),
        )

    def person_israel(self) -> LegacyPerson:
        """Israel Fermín Montilla, por el correo y la página del PyConVE 2012."""
        return self.person(
            name='Israel Fermín Montilla',
            login='iferminm',
            spanish_role='PyConVE 2012',
            english_role='PyConVE 2012',
            spanish_contribution=(
                'El 30 de julio de 2012 escribió a conferences@python.org que el PyConVE sería el 1, 2 y 3 de '
                'noviembre de 2012 en la UCAB. En marzo de 2013 agregó la página de ese evento en el sitio viejo.'
            ),
            english_contribution=(
                'On 30 July 2012 he wrote to conferences@python.org that PyConVE would be 1, 2, and 3 November 2012 '
                'at UCAB. In March 2013 he added that event’s page to the old site.'
            ),
        )

    def person_jesus(self) -> LegacyPerson:
        """Jesús Gómez, por la lámina que lleva su nombre. La entrevista va en la otra sección."""
        return self.person(
            name='Jesús Gómez',
            login='jgomo3',
            spanish_role='PyDay Maracay, 2013',
            english_role='PyDay Maracay, 2013',
            spanish_contribution=(
                'Autor de la presentación «Todos deberían programar», PyDay Maracay, 23 de noviembre de 2013. '
                'La lámina lleva su nombre y el commit del 1 de diciembre de 2013, en materiales-eventos, es suyo.'
            ),
            english_contribution=(
                'Author of the talk “Todos deberían programar”, PyDay Maracay, 23 November 2013. The slide carries '
                'his name, and the commit of 1 December 2013, in materiales-eventos, is his.'
            ),
        )

    def person_luis(self) -> LegacyPerson:
        """Luis Alberto Santana, por el CNAME hacia python.org.ve."""
        return self.person(
            name='Luis Alberto Santana',
            login='jackboot7',
            spanish_role='Sitio viejo, 2016',
            english_role='Old site, 2016',
            spanish_contribution=(
                'Agregó el CNAME hacia python.org.ve el 4 de febrero de 2016, en pyve/pyve.github.io.'
            ),
            english_contribution=(
                'Added the CNAME pointing at python.org.ve on 4 February 2016, in pyve/pyve.github.io.'
            ),
        )

    def person_leonardo(self) -> LegacyPerson:
        """Leonardo Caballero, por la sección y las fotos del Día de Plone."""
        return self.person(
            name='Leonardo Caballero',
            login='macagua',
            spanish_role='Día de Plone, 2013',
            english_role='Plone Day, 2013',
            spanish_contribution=(
                'En octubre y noviembre de 2013 agregó la sección del Día de Plone en Venezuela 2013 en el sitio viejo, '
                'y el 28 de noviembre subió las fotos del PloneDay Caracas a materiales-eventos.'
            ),
            english_contribution=(
                'In October and November 2013 he added the Día de Plone en Venezuela 2013 section to the old site, '
                'and on 28 November he uploaded the PloneDay Caracas photos to materiales-eventos.'
            ),
        )

    def person_francisco(self) -> LegacyPerson:
        """Francisco Palm, por el sitio de PyTatuy 2013."""
        return self.person(
            name='Francisco Palm',
            login='map0logo',
            spanish_role='PyTatuy 2013',
            english_role='PyTatuy 2013',
            spanish_contribution=(
                'El 21 de noviembre de 2013 metió el sitio de PyTatuy en el repositorio del sitio viejo. El encuentro '
                'fue el 23 de noviembre en el Colegio Universitario Hotel Escuela de Los Andes Venezolanos, en Mérida.'
            ),
            english_contribution=(
                'On 21 November 2013 he added the PyTatuy site to the old site repository. The gathering was on '
                '23 November at the Colegio Universitario Hotel Escuela de Los Andes Venezolanos, in Mérida.'
            ),
        )

    def person_hernan(self) -> LegacyPerson:
        """Hernán Ramírez, por la página de la fundación en el sitio viejo."""
        return self.person(
            name='Hernán Ramírez',
            login='hernanramirez',
            spanish_role='Página de la fundación, 2016',
            english_role='Foundation page, 2016',
            spanish_contribution=(
                'En febrero de 2016 agregó la página de la fundación en pyve/pyve.github.io '
                '(content/fundacion/contents.lr). Jesús Gómez la volvió a incluir el 6 de febrero de 2016.'
            ),
            english_contribution=(
                'In February 2016 he added the foundation page on pyve/pyve.github.io (content/fundacion/contents.lr). '
                'Jesús Gómez included it again on 6 February 2016.'
            ),
        )

    def person_sebastian(self) -> LegacyPerson:
        """Sebastián Magrí, por la cartelera de empleos del sitio viejo."""
        return self.person(
            name='Sebastián Magrí',
            login='sebasmagri',
            spanish_role='Cartelera de empleos, 2014',
            english_role='Job board, 2014',
            spanish_contribution=(
                'El 11 de noviembre de 2014 agregó la cartelera de empleos en el sitio viejo. Antes había cargado '
                'la lista de pythonistas (29 de marzo de 2013) y el Google Calendar de eventos (17 de noviembre de 2013).'
            ),
            english_contribution=(
                'On 11 November 2014 he added the job board to the old site. Before that he loaded the pythonistas '
                'list (29 March 2013) and the events Google Calendar (17 November 2013).'
            ),
        )

    def person_wil(self) -> LegacyPerson:
        """Wil Alvarez, por el sitio responsive y CONTRIBUTING.md."""
        return self.person(
            name='Wil Alvarez',
            login='satanas',
            spanish_role='Sitio responsive, 2016',
            english_role='Responsive site, 2016',
            spanish_contribution=(
                'En febrero de 2016 dejó el index, la navegación y el pie del sitio viejo en responsive, y agregó '
                'CONTRIBUTING.md.'
            ),
            english_contribution=(
                'In February 2016 he made the old site’s index, navigation, and footer responsive, and added '
                'CONTRIBUTING.md.'
            ),
        )

    def person_manuel(self) -> LegacyPerson:
        """Manuel Márquez, por el home y la página Comunidad de 2016."""
        return self.person(
            name='Manuel Márquez',
            login='mamcode',
            spanish_role='Página Comunidad, 2016',
            english_role='Community page, 2016',
            spanish_contribution=(
                'Entre el 15 de enero y el 5 de febrero de 2016 armó el home y la página Comunidad del sitio viejo, '
                'con la sección de eventos.'
            ),
            english_contribution=(
                'Between 15 January and 5 February 2016 he built the old site’s home and Comunidad page, including '
                'the events section.'
            ),
        )

    def person_david(self) -> LegacyPerson:
        """David Hernández, por el afiche de PyTatuy 2016 y la ficha de 2019."""
        return self.person(
            name='David Hernández',
            login='davidhdz',
            spanish_role='PyTatuy 2016 y 2019',
            english_role='PyTatuy 2016 and 2019',
            spanish_contribution=(
                'Hizo el afiche y el programa de PyTatuy 2016 en materiales-eventos (carpeta 20160212-PyDay-Merida). '
                'El 6 de septiembre de 2019 agregó la ficha de PyTatuy 2019 en el sitio viejo.'
            ),
            english_contribution=(
                'He made the PyTatuy 2016 poster and program in materiales-eventos (folder 20160212-PyDay-Merida). '
                'On 6 September 2019 he added the PyTatuy 2019 page to the old site.'
            ),
        )

    def person_mariano(self) -> LegacyPerson:
        """Mariano Ramirez, nombrado en la ficha del PyDay Caracas 2016. Sin login en esa ficha."""
        return self.person(
            name='Mariano Ramirez',
            spanish_role='PyDay Caracas 2016',
            english_role='PyDay Caracas 2016',
            spanish_contribution=(
                'Charla «Bots en Telegram y Django», 22 de abril de 2016. La ficha está en '
                'content/eventos/pyday-caracas-2016-1 del sitio viejo y no trae usuario de GitHub.'
            ),
            english_contribution=(
                'Talk “Bots en Telegram y Django”, 22 April 2016. The card is in content/eventos/pyday-caracas-2016-1 '
                'on the old site and has no GitHub login.'
            ),
        )

    def person_rafael(self) -> LegacyPerson:
        """Rafael D. Torres R., nombrado en dos fichas del mismo PyDay. Sin login."""
        return self.person(
            name='Rafael D. Torres R.',
            spanish_role='PyDay Caracas 2016',
            english_role='PyDay Caracas 2016',
            spanish_contribution=(
                'Charlas «Python y Selenium» y «Instalación y personalización de pydev en eclipse», 22 de abril de 2016, '
                'en la ficha del PyDay Caracas. Esa ficha no trae usuario de GitHub.'
            ),
            english_contribution=(
                'Talks “Python y Selenium” and “Instalación y personalización de pydev en eclipse”, 22 April 2016, '
                'on the PyDay Caracas card. That card has no GitHub login.'
            ),
        )

    def person_fernando(self) -> LegacyPerson:
        """Fernando Crema, nombrado en el taller del 22 de abril. Sin login."""
        return self.person(
            name='Fernando Crema',
            spanish_role='PyDay Caracas 2016',
            english_role='PyDay Caracas 2016',
            spanish_contribution=(
                'Taller «Machine Learning con Scikit-Learn», 22 de abril de 2016, en la ficha del PyDay Caracas. '
                'Esa ficha no trae usuario de GitHub.'
            ),
            english_contribution=(
                'Workshop “Machine Learning con Scikit-Learn”, 22 April 2016, on the PyDay Caracas card. '
                'That card has no GitHub login.'
            ),
        )

    def person_flavio(self) -> LegacyPerson:
        """Flavio Percoco Premoli, nombrado en el programa del 12 de febrero de 2016. Sin login."""
        return self.person(
            name='Flavio Percoco Premoli',
            spanish_role='PyTatuy 2016',
            english_role='PyTatuy 2016',
            spanish_contribution=(
                'En el programa del viernes 12 de febrero de 2016: «IaaS beyond Infrastructure» y '
                "«System Integration: OpenStack's success story», y el panel. El programa no trae usuario de GitHub."
            ),
            english_contribution=(
                'On the Friday 12 February 2016 program: “IaaS beyond Infrastructure” and “System Integration: '
                "OpenStack's success story”, and the panel. The program has no GitHub login."
            ),
        )

    def person_ernesto(self) -> LegacyPerson:
        """Ernesto Crespo, nombrado en el mismo programa. Sin login."""
        return self.person(
            name='Ernesto Crespo',
            spanish_role='PyTatuy 2016',
            english_role='PyTatuy 2016',
            spanish_contribution=(
                'En el programa del viernes 12 de febrero de 2016: «Usando Django con Docker», y el panel. '
                'El programa no trae usuario de GitHub.'
            ),
            english_contribution=(
                'On the Friday 12 February 2016 program: “Usando Django con Docker”, and the panel. '
                'The program has no GitHub login.'
            ),
        )

    def person_miguel_angel(self) -> LegacyPerson:
        """Miguel Angel Rivera Notararigo, nombrado en 2016 y en 2019. Sin login en esas fichas."""
        return self.person(
            name='Miguel Angel Rivera Notararigo',
            spanish_role='PyTatuy 2016',
            english_role='PyTatuy 2016',
            spanish_contribution=(
                'En el programa de PyTatuy 2016: «Desarrollo de alto rendimiento con Wheezy Web». En la ficha de '
                'PyTatuy 2019: «Programar con Vim (casi) donde sea». Ninguna de las dos trae usuario de GitHub.'
            ),
            english_contribution=(
                'On the PyTatuy 2016 program: “Desarrollo de alto rendimiento con Wheezy Web”. On the PyTatuy 2019 '
                'page: “Programar con Vim (casi) donde sea”. Neither one has a GitHub login.'
            ),
        )

    def person_leonardo_alviarez(self) -> LegacyPerson:
        """Leonardo Alviarez, nombrado en PyTatuy 2019. La ficha no trae login."""
        return self.person(
            name='Leonardo Alviarez',
            spanish_role='PyTatuy 2019',
            english_role='PyTatuy 2019',
            spanish_contribution=(
                'Charla «Ambientes de desarrollo usando pyenv y pipenv», PyTatuy 2019, 13 de septiembre. '
                'La ficha no trae usuario de GitHub.'
            ),
            english_contribution=(
                'Talk “Ambientes de desarrollo usando pyenv y pipenv”, PyTatuy 2019, 13 September. '
                'The page has no GitHub login.'
            ),
        )

    def person_carlos_gutierrez(self) -> LegacyPerson:
        """Carlos Gutiérrez, nombrado en PyTatuy 2019. La ficha no trae login."""
        return self.person(
            name='Carlos Gutiérrez',
            spanish_role='PyTatuy 2019',
            english_role='PyTatuy 2019',
            spanish_contribution=(
                'Charla «Procesamiento de lenguaje natural con Python», PyTatuy 2019, 13 de septiembre. '
                'La ficha no trae usuario de GitHub.'
            ),
            english_contribution=(
                'Talk “Procesamiento de lenguaje natural con Python”, PyTatuy 2019, 13 September. '
                'The page has no GitHub login.'
            ),
        )

    def person_nelson(self) -> LegacyPerson:
        """Nelson Carrasquel, nombrado en PyTatuy 2019. La ficha no trae login."""
        return self.person(
            name='Nelson Carrasquel',
            spanish_role='PyTatuy 2019',
            english_role='PyTatuy 2019',
            spanish_contribution=(
                'Charla «Automatización industrial con Python (Rackio Framework)», PyTatuy 2019, 13 de septiembre. '
                'La ficha no trae usuario de GitHub.'
            ),
            english_contribution=(
                'Talk “Automatización industrial con Python (Rackio Framework)”, PyTatuy 2019, 13 September. '
                'The page has no GitHub login.'
            ),
        )
