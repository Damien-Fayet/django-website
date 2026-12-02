from django.db import migrations, models

# Anciennes sous-catégories (0009) -> famille.
FAMILIES = {
    "personnage": ["personnage_reel", "personnage_fictif", "personnage_mort_vivant"],
    "divertissement": ["film", "serie", "emission_tv", "chanson"],
    "vie_quotidienne": ["objet"],
}


def to_families(apps, schema_editor):
    Puzzle = apps.get_model("avent2026", "Puzzle")
    for family, old in FAMILIES.items():
        Puzzle.objects.filter(category__in=old).update(category=family)


class Migration(migrations.Migration):

    dependencies = [("avent2026", "0009_puzzle_category")]

    operations = [
        migrations.AlterField(
            model_name="puzzle",
            name="category",
            field=models.CharField(
                blank=True,
                choices=[("personnage", "Personnage"), ("divertissement", "Divertissement"),
                         ("vie_quotidienne", "Vie quotidienne")],
                help_text="Devinettes seulement : mise en avant au joueur sur la page.",
                max_length=24,
                verbose_name="Catégorie",
            ),
        ),
        migrations.RunPython(to_families, migrations.RunPython.noop),
    ]
