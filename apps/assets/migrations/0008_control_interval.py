from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("assets", "0007_correction_audit")]

    operations = [
        migrations.AddField(
            model_name="equipmentcontrol",
            name="interval_months",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, verbose_name="periodicite en mois",
                choices=[(3, "3 mois"), (6, "6 mois"), (12, "12 mois"), (24, "24 mois")],
            ),
        ),
    ]
