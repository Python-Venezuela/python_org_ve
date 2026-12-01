"""Falla si alguno de los dos temas se cae del contraste que promete."""

from django.conf import settings
from django.test import SimpleTestCase

from pyve_web.pyve_site.core.contrast import PaletteCheck, PaletteSheet


class PaletteContrastTests(SimpleTestCase):
    """Los tokens claros y oscuros se leen bien, sin base de datos."""

    def test_both_themes_clear_their_ratios(self) -> None:
        """El texto corrido se queda cerca de 7:1 y el resto en WCAG AA."""
        light = PaletteSheet.theme(dark=False)
        dark = PaletteSheet.theme(dark=True)
        self.assertEqual(light['primary'], '#142f4a')
        self.assertEqual(light['warning'], '#f7d117')
        self.assertEqual(dark['primary'], '#f7d117')
        self.assertEqual(dark['background'], '#0b1726')
        self.assertEqual(dark['flag-red'], light['flag-red'])
        self.assertEqual(PaletteCheck.failures(tokens=light), [])
        self.assertEqual(PaletteCheck.failures(tokens=dark), [])

    def test_compiled_stylesheet_carries_both_themes(self) -> None:
        """La hoja compilada trae la base clara y el override oscuro."""
        css_path = settings.BASE_DIR / 'pyve_web' / 'static' / 'pyve_web' / 'bundle' / 'assets' / 'pyve.css'
        css = css_path.read_text(encoding='utf-8')
        self.assertIn('--background', css)
        self.assertIn('248 250 252', css)
        self.assertIn('11 23 38', css)
        self.assertIn('247 209 23', css)
        self.assertIn(':root.dark', css)
