"""Fichas que la plantilla de Legado ya recibe en un solo idioma.

El catálogo arma estos objetos. La plantilla no elige el idioma: lo recibe listo.
"""


class LegacyLink:
    """Un enlace con la etiqueta que ve quien lee."""

    def __init__(self, *, label: str, url: str) -> None:
        """Guarda el texto del enlace y la dirección."""
        self.label = label
        self.url = url


class LegacyInterview:
    """Una entrevista de 2018, con el reproductor y el crédito al lado."""

    def __init__(
        self,
        *,
        name: str,
        github_login: str,
        github_url: str,
        video_id: str,
        credit: str,
        frame_title: str,
        sources: list[LegacyLink],
    ) -> None:
        """Guarda a la persona, el video y las fuentes que sostienen el crédito."""
        self.name = name
        self.github_login = github_login
        self.github_url = github_url
        self.video_id = video_id
        self.credit = credit
        self.frame_title = frame_title
        self.sources = sources

    def embed_url(self) -> str:
        """Arma el reproductor embebido, sin cookies de YouTube."""
        return f'https://www.youtube-nocookie.com/embed/{self.video_id}'

    def watch_url(self) -> str:
        """Arma el enlace para abrir la entrevista en YouTube."""
        return f'https://www.youtube.com/watch?v={self.video_id}'


class LegacyEvent:
    """Un evento pasado, con la fecha, el lugar si se conoce, y los materiales."""

    def __init__(self, *, title: str, when: str, where: str, summary: str, links: list[LegacyLink]) -> None:
        """Guarda el relato del evento y los enlaces a las piezas que lo sostienen."""
        self.title = title
        self.when = when
        self.where = where
        self.summary = summary
        self.links = links


class LegacyResource:
    """Un repositorio o un canal, con la nota de qué se pudo verificar."""

    def __init__(self, *, kicker: str, title: str, note: str, url: str, link_label: str) -> None:
        """Guarda el título, la nota y el único enlace de la ficha."""
        self.kicker = kicker
        self.title = title
        self.note = note
        self.url = url
        self.link_label = link_label


class LegacyPerson:
    """Una persona de la cuadrícula, con un aporte concreto y el GitHub si está verificado."""

    def __init__(
        self,
        *,
        name: str,
        role: str,
        contribution: str,
        github_login: str = '',
        github_url: str = '',
    ) -> None:
        """Guarda el nombre, el crédito corto y, si existe, el perfil."""
        self.name = name
        self.role = role
        self.contribution = contribution
        self.github_login = github_login
        self.github_url = github_url
