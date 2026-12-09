"""Parc roulant, engins, nacelles et historique CT/VGP."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("assets", "0003_operating_days"),
        ("core", "0003_audit_action_idx"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="equipment", name="asset_kind",
            field=models.CharField(
                max_length=16, default="general", verbose_name="categorie de materiel",
                choices=[
                    ("general", "Materiel general"), ("vehicle", "Vehicule routier"),
                    ("machine", "Engin de chantier"), ("lifting", "Nacelle / levage"),
                    ("tool", "Outillage"), ("facility", "Installation / batiment"),
                ],
            ),
        ),
        migrations.AddField(
            model_name="equipment", name="registration_plate",
            field=models.CharField(max_length=32, blank=True, verbose_name="immatriculation"),
        ),
        migrations.AddField(
            model_name="equipment", name="vin",
            field=models.CharField(max_length=64, blank=True, verbose_name="numero VIN / chassis"),
        ),
        migrations.AddField(
            model_name="equipment", name="first_registration",
            field=models.DateField(null=True, blank=True, verbose_name="premiere mise en circulation"),
        ),
        migrations.CreateModel(
            name="EquipmentControl",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="créé le")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="modifié le")),
                ("kind", models.CharField(max_length=12, choices=[("ct", "Controle technique"), ("vgp", "Verification generale periodique"), ("other", "Autre verification")], verbose_name="type de controle")),
                ("performed_on", models.DateField(verbose_name="date de verification")),
                ("next_due_on", models.DateField(null=True, blank=True, verbose_name="prochaine echeance")),
                ("result", models.CharField(max_length=16, choices=[("pass", "Conforme"), ("observations", "Observations"), ("fail", "Non conforme")], verbose_name="resultat")),
                ("inspector", models.CharField(max_length=160, blank=True, verbose_name="organisme / controleur")),
                ("report_reference", models.CharField(max_length=120, blank=True, verbose_name="reference du rapport")),
                ("notes", models.TextField(blank=True, verbose_name="observations")),
                ("created_by", models.ForeignKey(blank=True, editable=False, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL, verbose_name="créé par")),
                ("tenant", models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.tenant")),
                ("equipment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="controls", to="assets.equipment", verbose_name="equipement")),
            ],
            options={
                "verbose_name": "controle reglementaire",
                "verbose_name_plural": "controles reglementaires",
                "ordering": ["-performed_on", "-pk"],
            },
        ),
        migrations.AddIndex(
            model_name="equipmentcontrol",
            index=models.Index(fields=["tenant", "kind", "next_due_on"], name="asset_control_due_idx"),
        ),
    ]
