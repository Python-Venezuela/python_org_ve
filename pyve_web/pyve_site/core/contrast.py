"""Mide la paleta pública contra los contrastes de WCAG."""

import re
from pathlib import Path


class ContrastRatio:
    """Contraste WCAG 2 entre dos colores escritos como #rrggbb."""

    SRGB_CUTOFF = 0.04045
    CONTRAST_OFFSET = 0.05

    @staticmethod
    def channel(value: int) -> float:
        """Pasa un canal sRGB de 0 a 255 a luz lineal."""
        amount = value / 255
        if amount <= ContrastRatio.SRGB_CUTOFF:
            return amount / 12.92
        return ((amount + 0.055) / 1.055) ** 2.4

    @staticmethod
    def luminance(hex_color: str) -> float:
        """Luminancia relativa de un color #rrggbb."""
        cleaned = hex_color.lstrip('#')
        red = ContrastRatio.channel(value=int(cleaned[0:2], 16))
        green = ContrastRatio.channel(value=int(cleaned[2:4], 16))
        blue = ContrastRatio.channel(value=int(cleaned[4:6], 16))
        return (0.2126 * red) + (0.7152 * green) + (0.0722 * blue)

    @staticmethod
    def between(foreground: str, background: str) -> float:
        """Relación de contraste del par, de 1 a 21."""
        lighter = max(
            ContrastRatio.luminance(hex_color=foreground),
            ContrastRatio.luminance(hex_color=background),
        )
        darker = min(
            ContrastRatio.luminance(hex_color=foreground),
            ContrastRatio.luminance(hex_color=background),
        )
        offset = ContrastRatio.CONTRAST_OFFSET
        return (lighter + offset) / (darker + offset)


class PaletteSheet:
    """Tokens de color declarados como canales RGB en la hoja de origen."""

    SOURCE = Path(__file__).resolve().parents[3] / 'pyve_styles' / 'src' / 'tailwind.custom.css'
    TOKEN = re.compile(r'--([a-z0-9-]+):\s*(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})\s*;')

    LIGHT = ':root {'
    # The dark block is `:root.dark`. The marker is the class the theme script adds.
    DARK = ':root.dark {'

    @classmethod
    def tokens(cls, *, marker: str = ':root {') -> dict[str, str]:
        """Lee los canales RGB de un bloque y los devuelve como #rrggbb."""
        text = cls.SOURCE.read_text(encoding='utf-8')
        start = text.index(marker)
        root = text[start:].split('}', maxsplit=1)[0]
        found: dict[str, str] = {}
        for name, red, green, blue in cls.TOKEN.findall(root):
            found[name] = f'#{int(red):02x}{int(green):02x}{int(blue):02x}'
        return found

    @classmethod
    def theme(cls, *, dark: bool = False) -> dict[str, str]:
        """Devuelve el tema claro, y encima el oscuro cuando dark es verdadero.

        La marca y la bandera se declaran una sola vez. El tema oscuro hereda
        lo que no vuelve a escribir, igual que el navegador.
        """
        light = cls.tokens(marker=cls.LIGHT)
        if not dark:
            return light
        return {**light, **cls.tokens(marker=cls.DARK)}


BODY_CONTRAST = 7.0
TEXT_CONTRAST = 4.5
UI_CONTRAST = 3.0


class PaletteCheck:
    """Pares que la gente sí ve, y el contraste que cada uno tiene que cumplir.

    El texto corrido apunta a 7:1. El resto del texto se queda en WCAG AA (4.5:1).
    El borde de un control y el anillo de foco son marcas de interfaz, así que
    piden 3:1. El filete (--border) es decorativo y no identifica un control,
    por eso no entra aquí. El anillo cae sobre la página y sobre las tarjetas.
    """

    PAIRS: tuple[tuple[str, str, str, float], ...] = (
        ('foreground', 'background', 'Body text on the page', BODY_CONTRAST),
        ('foreground', 'surface', 'Body text on a card', BODY_CONTRAST),
        ('muted', 'background', 'Secondary text on the page', TEXT_CONTRAST),
        ('muted', 'surface', 'Secondary text on a card', TEXT_CONTRAST),
        ('info', 'background', 'Links on the page', TEXT_CONTRAST),
        ('info', 'surface', 'Links on a card', TEXT_CONTRAST),
        ('secondary', 'background', 'Link hover on the page', TEXT_CONTRAST),
        ('secondary', 'surface', 'Link hover on a card', TEXT_CONTRAST),
        ('on-primary', 'primary', 'Label on the main button', TEXT_CONTRAST),
        ('on-warning', 'warning', 'Text on the yellow accent', TEXT_CONTRAST),
        ('foreground', 'background', 'Field text on the field', BODY_CONTRAST),
        ('danger', 'background', 'Error text on the page', TEXT_CONTRAST),
        ('danger', 'surface', 'Error text on a card', TEXT_CONTRAST),
        ('control-border', 'background', 'Control border against the page', UI_CONTRAST),
        ('control-border', 'surface', 'Control border against a card', UI_CONTRAST),
        ('focus', 'background', 'Focus ring against the page', UI_CONTRAST),
        ('focus', 'surface', 'Focus ring against a card', UI_CONTRAST),
        ('flag-red', 'background', 'Flag red against the page', UI_CONTRAST),
        ('background', 'foreground', 'Language pill, the two theme colors swapped', BODY_CONTRAST),
    )

    @classmethod
    def report(cls, tokens: dict[str, str]) -> list[tuple[str, float, float]]:
        """Devuelve la etiqueta de cada par, el contraste medido y el mínimo que pide."""
        rows: list[tuple[str, float, float]] = []
        for foreground, background, label, minimum in cls.PAIRS:
            ratio = ContrastRatio.between(
                foreground=tokens[foreground],
                background=tokens[background],
            )
            rows.append((label, ratio, minimum))
        return rows

    @classmethod
    def failures(cls, tokens: dict[str, str]) -> list[str]:
        """Nombra los pares que se quedan por debajo de su mínimo."""
        short: list[str] = []
        for label, ratio, minimum in cls.report(tokens=tokens):
            if ratio < minimum:
                short.append(f'{label} is {ratio:.2f}, needs {minimum:.1f}')
        return short
