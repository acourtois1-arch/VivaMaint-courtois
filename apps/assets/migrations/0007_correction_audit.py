"""Annulations tracees, sans suppression destructive des historiques ni mouvements de stock."""
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("assets", "0006_equipment_maintenance"),
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="equipmentmaintenance", name="cancelled_at",
            field=models.DateTimeField(blank=True, editable=False, null=True, verbose_name="annule le"),
        ),
        migrations.AddField(
            model_name="equipmentmaintenance", name="cancelled_by",
            field=models.ForeignKey(blank=True, editable=False, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="+", to="accounts.user"),
        ),
        migrations.AddField(
            model_name="equipmentmaintenance", name="cancellation_reason",
            field=models.CharField(blank=True, max_length=500, verbose_name="motif d'annulation"),
        ),
        migrations.AddField(
            model_name="equipmentmaintenance", name="reversal_movement",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    related_name="+", to="inventory.stockmovement"),
        ),
        migrations.AddField(
            model_name="meterreading", name="cancelled_at",
            field=models.DateTimeField(blank=True, editable=False, null=True, verbose_name="annule le"),
        ),
        migrations.AddField(
            model_name="meterreading", name="cancelled_by",
            field=models.ForeignKey(blank=True, editable=False, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="+", to="accounts.user"),
        ),
        migrations.AddField(
            model_name="meterreading", name="cancellation_reason",
            field=models.CharField(blank=True, max_length=500, verbose_name="motif d'annulation"),
        ),
    ]
