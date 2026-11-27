"""Fails if the dark palette drops below the contrast it promises."""

from django.conf import settings
from django.test import SimpleTestCase

from pyve_web.pyve_site.contrast import PaletteCheck, PaletteSheet


class PaletteContrastTests(SimpleTestCase):
    """The dark theme tokens stay readable without a database."""

    def test_text_and_ui_pairs_clear_their_ratios(self) -> None:
        """Body copy stays near 7:1 and the other text stays at WCAG AA."""
        tokens = PaletteSheet.tokens()
        self.assertEqual(tokens['gold'], '#fcd116')
        self.assertEqual(tokens['solid'], '#fcd116')
        failures = PaletteCheck.failures(tokens=tokens)
        self.assertEqual(failures, [])

    def test_compiled_stylesheet_carries_the_dark_tokens(self) -> None:
        """The CSS file collectstatic ships is the dark palette, not a stale build."""
        css = (settings.PROJECT_DIR / 'static/pyve_web/css/pyve_web.css').read_text(encoding='utf-8')
        self.assertIn('#fcd116', css)
        self.assertIn('#141210', css)
        self.assertIn('#f4f0e6', css)
