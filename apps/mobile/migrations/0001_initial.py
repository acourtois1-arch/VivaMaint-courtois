"""Journal transactionnel des operations terrain."""
import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("core", "0003_audit_action_idx"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="MobileOperation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="créé le")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="modifié le")),
                ("operation_id", models.UUIDField(default=uuid.uuid4, verbose_name="identifiant operation")),
                ("kind", models.CharField(max_length=40, verbose_name="operation")),
                ("payload_hash", models.CharField(max_length=64, verbose_name="empreinte contenu")),
                ("result", models.JSONField(default=dict, verbose_name="resultat")),
                ("created_by", models.ForeignKey(blank=True, editable=False, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL, verbose_name="créé par")),
                ("tenant", models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.tenant")),
            ],
            options={
                "verbose_name": "operation mobile",
                "verbose_name_plural": "operations mobiles",
            },
        ),
        migrations.AddConstraint(
            model_name="mobileoperation",
            constraint=models.UniqueConstraint(fields=("tenant", "operation_id"), name="uniq_mobile_operation_tenant"),
        ),
        migrations.AddIndex(
            model_name="mobileoperation",
            index=models.Index(fields=["tenant", "created_at"], name="mobile_op_tenant_date_idx"),
        ),
    ]
