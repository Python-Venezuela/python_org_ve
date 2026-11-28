"""Fails if either theme drops below the contrast it promises."""

import json

from django.conf import settings
from django.test import SimpleTestCase

from pyve_web.pyve_site.contrast import PaletteCheck, PaletteSheet


class PaletteContrastTests(SimpleTestCase):
    """Light and dark token sets stay readable without a database."""

    def test_both_themes_clear_their_ratios(self) -> None:
        """Body copy stays near 7:1 and the other text stays at WCAG AA."""
        light = PaletteSheet.tokens(marker=PaletteSheet.LIGHT)
        dark = PaletteSheet.tokens(marker=PaletteSheet.DARK)
        self.assertEqual(light['gold'], '#d9a441')
        self.assertEqual(light['solid'], '#164e7a')
        self.assertEqual(dark['gold'], '#fcd116')
        self.assertEqual(dark['solid'], '#fcd116')
        self.assertEqual(PaletteCheck.failures(tokens=light), [])
        self.assertEqual(PaletteCheck.failures(tokens=dark), [])

    def test_compiled_stylesheet_carries_both_themes(self) -> None:
        """The CSS Vite writes contains the light base and the dark override."""
        manifest_path = (
            settings.BASE_DIR / 'pyve_web' / 'static' / 'pyve_web' / 'bundle' / 'manifest.json'
        )
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        css_name = manifest['src/main.js']['css'][0]
        css = (manifest_path.parent / css_name).read_text(encoding='utf-8')
        self.assertIn('#f3efe4', css)
        self.assertIn('#132338', css)
        self.assertIn('#fcd116', css)
        self.assertIn('#141210', css)
        self.assertIn('.dark', css)
