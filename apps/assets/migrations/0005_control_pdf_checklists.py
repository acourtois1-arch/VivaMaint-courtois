"""Grilles VGP et rapports PDF dans la fiche de controle."""
from django.db import migrations, models
import apps.core.models


class Migration(migrations.Migration):
    dependencies = [
        ("assets", "0004_fleet_controls"),
    ]

    operations = [
        migrations.AddField(
            model_name="equipmentcontrol",
            name="template_code",
            field=models.CharField(blank=True, max_length=24, verbose_name="modele de grille VGP"),
        ),
        migrations.AddField(
            model_name="equipmentcontrol",
            name="checklist",
            field=models.JSONField(blank=True, default=dict, verbose_name="reponses a la grille VGP"),
        ),
        migrations.AddField(
            model_name="equipmentcontrol",
            name="report_pdf",
            field=models.FileField(blank=True, upload_to="control_reports/%Y/%m/",
                                   validators=[apps.core.models.validate_attachment], verbose_name="rapport PDF"),
        ),
        migrations.AddField(
            model_name="equipmentcontrol",
            name="pdf_checksum",
            field=models.CharField(blank=True, editable=False, max_length=64, verbose_name="empreinte du PDF"),
        ),
    ]
