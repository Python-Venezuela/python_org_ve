"""Las páginas del hub que ya existían entran al menú de Comunidad.

Wagtail las creó con «Mostrar en menús» apagado. Esta migración lo enciende
una sola vez. Si alguien lo apaga después, el comando de alta no lo vuelve a prender.
"""

from django.db import migrations


class HubMenuSeed:
    """Enciende el menú en las páginas del hub que siguen con el valor inicial."""

    MODELS = (
        'aboutpagemodel',
        'codeofconductpagemodel',
        'contributepagemodel',
        'eventindexpagemodel',
        'governancepagemodel',
        'legacypagemodel',
        'organizerspagemodel',
        'resourcespagemodel',
    )

    @staticmethod
    def apply(apps, schema_editor) -> None:
        """Marca esas páginas para que Comunidad las liste."""
        ContentType = apps.get_model('contenttypes', 'ContentType')
        Page = apps.get_model('wagtailcore', 'Page')
        type_ids = ContentType.objects.filter(
            app_label='pyve_site',
            model__in=HubMenuSeed.MODELS,
        ).values_list('id', flat=True)
        Page.objects.filter(content_type_id__in=type_ids, show_in_menus=False).update(show_in_menus=True)


class Migration(migrations.Migration):

    dependencies = [
        ('pyve_site', '0007_legacy_page'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.RunPython(HubMenuSeed.apply, migrations.RunPython.noop),
    ]
