"""La portada queda en la convocatoria, y dos borradores salen del menú.

Gobernanza y organizadores siguen publicados en su URL. El cuerpo viejo de
la portada se vacía para que no vuelva si alguien reactiva el stream.
"""

from django.db import migrations


SPANISH_DESCRIPTION = 'Estamos reconstruyendo Python Venezuela. Entra al grupo de WhatsApp o apúntate a la lista.'
ENGLISH_DESCRIPTION = 'We are rebuilding Python Venezuela. Join the WhatsApp group or sign up for the list.'


def point_home_at_the_call(apps, schema_editor) -> None:
    """Pone la descripción de la convocatoria y vacía el cuerpo guardado."""
    Home = apps.get_model('pyve_site', 'PyVEHomePageModel')
    Locale = apps.get_model('wagtailcore', 'Locale')
    english_ids = list(Locale.objects.filter(language_code='en').values_list('id', flat=True))
    Home.objects.filter(locale_id__in=english_ids).update(
        search_description=ENGLISH_DESCRIPTION,
        body=[],
    )
    Home.objects.exclude(locale_id__in=english_ids).update(
        search_description=SPANISH_DESCRIPTION,
        body=[],
    )


def hide_draft_directories_from_menus(apps, schema_editor) -> None:
    """Quita gobernanza y organizadores del menú, sin borrar las páginas."""
    ContentType = apps.get_model('contenttypes', 'ContentType')
    Page = apps.get_model('wagtailcore', 'Page')
    hidden_ids = ContentType.objects.filter(
        app_label='pyve_site',
        model__in=['governancepagemodel', 'organizerspagemodel'],
    ).values_list('id', flat=True)
    Page.objects.filter(content_type_id__in=list(hidden_ids)).update(show_in_menus=False)


def apply(apps, schema_editor) -> None:
    """Aplica los dos ajustes de la convocatoria en un solo paso."""
    point_home_at_the_call(apps, schema_editor)
    hide_draft_directories_from_menus(apps, schema_editor)


class Migration(migrations.Migration):

    dependencies = [
        ('pyve_site', '0008_hub_pages_in_menus'),
    ]

    operations = [
        migrations.RunPython(apply, migrations.RunPython.noop),
    ]
