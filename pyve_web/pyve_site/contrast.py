"""Measures the public palette against WCAG contrast ratios."""

import re
from pathlib import Path


class ContrastRatio:
    """WCAG 2 contrast between two colors written as #rrggbb."""

    SRGB_CUTOFF = 0.04045
    CONTRAST_OFFSET = 0.05

    @staticmethod
    def channel(value: int) -> float:
        """Turns one 0-255 sRGB channel into linear light."""
        amount = value / 255
        if amount <= ContrastRatio.SRGB_CUTOFF:
            return amount / 12.92
        return ((amount + 0.055) / 1.055) ** 2.4

    @staticmethod
    def luminance(hex_color: str) -> float:
        """Relative luminance of a #rrggbb color."""
        cleaned = hex_color.lstrip('#')
        red = ContrastRatio.channel(value=int(cleaned[0:2], 16))
        green = ContrastRatio.channel(value=int(cleaned[2:4], 16))
        blue = ContrastRatio.channel(value=int(cleaned[4:6], 16))
        return (0.2126 * red) + (0.7152 * green) + (0.0722 * blue)

    @staticmethod
    def between(foreground: str, background: str) -> float:
        """Contrast ratio for the pair, from 1 to 21."""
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
    """Color tokens declared on :root in the Tailwind source."""

    SOURCE = Path(__file__).resolve().parents[2] / 'pyve_styles' / 'src' / 'main.css'
    TOKEN = re.compile(r'--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;')

    LIGHT = ':root {'
    DARK = '.dark {'

    @classmethod
    def tokens(cls, *, marker: str = ':root {') -> dict[str, str]:
        """Reads the hex custom properties from one theme block."""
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
    """Pairs a reader actually sees, and the ratio each one must clear.

    Body copy aims for 7:1. Other text stays at WCAG AA (4.5:1). Borders and
    the focus ring are UI marks, so they clear 3:1 against the surface they
    sit on. The focus ring is offset onto the page, not drawn on top of the
    yellow button, so it is checked against the page and the cards.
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
        """Returns each pair's label, measured ratio, and required minimum."""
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
        """Names the pairs that fall short of their minimum."""
        short: list[str] = []
        for label, ratio, minimum in cls.report(tokens=tokens):
            if ratio < minimum:
                short.append(f'{label} is {ratio:.2f}, needs {minimum:.1f}')
        return short
