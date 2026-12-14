"""Journal des operations de maintenance des machines."""
from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):
    dependencies = [
        ("assets", "0005_control_pdf_checklists"),
        ("inventory", "0003_item_barcode"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EquipmentMaintenance",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="créé le")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="modifié le")),
                ("kind", models.CharField(max_length=16, choices=[("oil", "Vidange / lubrification"), ("filter", "Filtre"), ("part", "Remplacement de piece"), ("inspection", "Inspection / entretien"), ("repair", "Reparation"), ("other", "Autre")], verbose_name="type de maintenance")),
                ("performed_on", models.DateField(verbose_name="date d'intervention")),
                ("description", models.TextField(verbose_name="travaux realises")),
                ("meter_value", models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True, verbose_name="compteur au moment du travail")),
                ("quantity", models.DecimalField(blank=True, decimal_places=3, max_digits=12, null=True, verbose_name="quantite de piece")),
                ("technician_name", models.CharField(blank=True, max_length=160, verbose_name="intervenant")),
                ("equipment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="maintenance_entries", to="assets.equipment")),
                ("item", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="inventory.item")),
                ("stock_movement", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="inventory.stockmovement")),
                ("tenant", models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.tenant")),
                ("created_by", models.ForeignKey(blank=True, editable=False, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL, verbose_name="créé par")),
            ],
            options={"ordering": ["-performed_on", "-pk"]},
        ),
        migrations.AddIndex(
            model_name="equipmentmaintenance",
            index=models.Index(fields=["tenant", "equipment", "performed_on"], name="asset_maint_equipment_idx"),
        ),
    ]
