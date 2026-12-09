"""Operations mobiles idempotentes, isolees par entreprise."""
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TenantScopedModel


class MobileOperation(TenantScopedModel):
    operation_id = models.UUIDField(_("identifiant operation"), default=uuid.uuid4)
    kind = models.CharField(_("operation"), max_length=40)
    payload_hash = models.CharField(_("empreinte contenu"), max_length=64)
    result = models.JSONField(_("resultat"), default=dict)

    class Meta:
        verbose_name = _("operation mobile")
        verbose_name_plural = _("operations mobiles")
        constraints = [
            models.UniqueConstraint(fields=["tenant", "operation_id"], name="uniq_mobile_operation_tenant"),
        ]
        indexes = [models.Index(fields=["tenant", "created_at"], name="mobile_op_tenant_date_idx")]

    def __str__(self):
        return f"{self.kind} {self.operation_id}"
