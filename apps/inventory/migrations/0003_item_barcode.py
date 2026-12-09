"""Permet plusieurs codes-barres pour une meme reference article."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0002_purchase_requests"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ItemBarcode",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="créé le")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="modifié le")),
                ("value", models.CharField(max_length=128, verbose_name="code-barres")),
                ("label", models.CharField(blank=True, max_length=100, verbose_name="libelle")),
                ("created_by", models.ForeignKey(blank=True, editable=False, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL, verbose_name="créé par")),
                ("item", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="barcodes", to="inventory.item", verbose_name="article")),
                ("tenant", models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.tenant")),
            ],
            options={
                "verbose_name": "code-barres d'article",
                "verbose_name_plural": "codes-barres d'articles",
                "ordering": ["value"],
            },
        ),
        migrations.AddConstraint(
            model_name="itembarcode",
            constraint=models.UniqueConstraint(fields=("tenant", "value"), name="uniq_item_barcode_per_tenant"),
        ),
    ]
