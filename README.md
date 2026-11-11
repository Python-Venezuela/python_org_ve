# Python Venezuela
## python.org.ve

### Internationalization

Spanish is the default language and keeps unprefixed URLs; English pages use `/en/`.
Unprefixed URLs always use Spanish, regardless of browser language or language cookie.
The language selector links to published translations and falls back to the target
language's homepage when a page has no published translation.

After deploying, run Django migrations and add the English locale in Wagtail's
Settings > Locales. Translate and publish the site homepage and its child pages in
Wagtail; until then, Wagtail falls back to the default page tree. Interface strings
are maintained in `pyve_web/locale` and must be compiled with `manage.py compilemessages`
after translation catalogs are changed.