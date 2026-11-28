"""Falla si alguno de los dos temas se cae del contraste que promete."""

from django.conf import settings
from django.test import SimpleTestCase

from pyve_web.pyve_site.core.contrast import PaletteCheck, PaletteSheet


class PaletteContrastTests(SimpleTestCase):
    """Los tokens claros y oscuros se leen bien, sin base de datos."""

    def test_both_themes_clear_their_ratios(self) -> None:
        """El texto corrido se queda cerca de 7:1 y el resto en WCAG AA."""
        light = PaletteSheet.tokens(marker=PaletteSheet.LIGHT)
        dark = PaletteSheet.tokens(marker=PaletteSheet.DARK)
        self.assertEqual(light['gold'], '#d9a441')
        self.assertEqual(light['solid'], '#164e7a')
        self.assertEqual(dark['gold'], '#fcd116')
        self.assertEqual(dark['solid'], '#fcd116')
        self.assertEqual(PaletteCheck.failures(tokens=light), [])
        self.assertEqual(PaletteCheck.failures(tokens=dark), [])

    def test_compiled_stylesheet_carries_both_themes(self) -> None:
        """La hoja compilada trae la base clara y el override oscuro."""
        css_path = settings.BASE_DIR / 'pyve_web' / 'static' / 'pyve_web' / 'bundle' / 'assets' / 'pyve.css'
        css = css_path.read_text(encoding='utf-8')
        self.assertIn('#f3efe4', css)
        self.assertIn('#132338', css)
        self.assertIn('#fcd116', css)
        self.assertIn('#141210', css)
        self.assertIn('.dark', css)
