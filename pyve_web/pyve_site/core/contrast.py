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
    """Tokens de color declarados en :root, en la hoja de origen."""

    SOURCE = Path(__file__).resolve().parents[3] / 'pyve_styles' / 'src' / 'main.css'
    TOKEN = re.compile(r'--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;')

    LIGHT = ':root {'
    DARK = '.dark {'

    @classmethod
    def tokens(cls, *, marker: str = ':root {') -> dict[str, str]:
        """Lee las propiedades hex de un bloque de tema."""
        text = cls.SOURCE.read_text(encoding='utf-8')
        start = text.index(marker)
        root = text[start:].split('}', maxsplit=1)[0]
        found: dict[str, str] = {}
        for name, color in cls.TOKEN.findall(root):
            found[name] = color.lower()
        return found


BODY_CONTRAST = 7.0
TEXT_CONTRAST = 4.5
UI_CONTRAST = 3.0


class PaletteCheck:
    """Pares que la gente sí ve, y el contraste que cada uno tiene que cumplir.

    El texto corrido apunta a 7:1. El resto del texto se queda en WCAG AA (4.5:1).
    Los bordes y el anillo de foco son marcas de interfaz, así que piden 3:1 contra
    la superficie donde están. El anillo cae sobre la página, no encima del botón
    amarillo, y por eso se mide contra la página y contra las tarjetas.
    """

    PAIRS: tuple[tuple[str, str, str, float], ...] = (
        ('ink', 'paper', 'Body text on the page', BODY_CONTRAST),
        ('ink', 'raised', 'Body text on a card', BODY_CONTRAST),
        ('muted', 'paper', 'Secondary text on the page', TEXT_CONTRAST),
        ('muted', 'raised', 'Secondary text on a card', TEXT_CONTRAST),
        ('blue', 'paper', 'Links on the page', TEXT_CONTRAST),
        ('blue', 'raised', 'Links on a card', TEXT_CONTRAST),
        ('blue-hover', 'paper', 'Link hover on the page', TEXT_CONTRAST),
        ('blue-hover', 'raised', 'Link hover on a card', TEXT_CONTRAST),
        ('on-solid', 'solid', 'Label on the main button', TEXT_CONTRAST),
        ('on-solid', 'solid-hover', 'Label on the hovered main button', TEXT_CONTRAST),
        ('on-gold', 'gold', 'Text on the yellow accent', TEXT_CONTRAST),
        ('ink', 'paper', 'Field text on the field', BODY_CONTRAST),
        ('danger', 'paper', 'Error text on the page', TEXT_CONTRAST),
        ('danger', 'raised', 'Error text on a card', TEXT_CONTRAST),
        ('line', 'paper', 'Border against the page', UI_CONTRAST),
        ('line', 'raised', 'Border against a card', UI_CONTRAST),
        ('focus', 'paper', 'Focus ring against the page', UI_CONTRAST),
        ('focus', 'raised', 'Focus ring against a card', UI_CONTRAST),
        ('flag-red', 'paper', 'Flag red against the page', UI_CONTRAST),
        ('paper', 'ink', 'Language pill, dark text on a light chip', BODY_CONTRAST),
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
