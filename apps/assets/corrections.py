"""Annulation administrative de saisies : toujours reversible et tracee.

Ne supprime ni les saisies ni les mouvements d'origine. Une piece consommee
lors d'une intervention est restituee par un nouveau mouvement de magasin.
"""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.models import AuditLog
from apps.core.services import log_action
from apps.inventory import services as stock_services

from .models import EquipmentMaintenance, Meter, MeterReading


def require_correction_admin(user):
    """Le role administrateur d'entreprise uniquement, jamais le super-admin plateforme."""
    if not user or not user.is_authenticated or not user.is_active or not user.tenant_id:
        raise PermissionDenied("Administrateur de l'entreprise requis.")
    if not user.role_id or user.role.code != "admin":
        raise PermissionDenied("Seul un administrateur de l'entreprise peut annuler une saisie.")


def _reason(reason):
    reason = (reason or "").strip()
    if len(reason) < 5 or len(reason) > 500:
        raise ValidationError("Indiquez un motif d'annulation de 5 a 500 caracteres.")
    return reason


@transaction.atomic
def cancel_maintenance(maintenance_id, *, user, reason, request=None):
    require_correction_admin(user)
    reason = _reason(reason)
    try:
        entry = EquipmentMaintenance.objects.select_for_update().select_related(
            "equipment", "stock_movement", "item",
        ).get(pk=maintenance_id)
    except EquipmentMaintenance.DoesNotExist as exc:
        raise PermissionDenied from exc
    if entry.tenant_id != user.tenant_id:
        raise PermissionDenied
    if entry.cancelled_at:
        raise ValidationError("Cette maintenance a deja ete annulee.")
    reversal = None
    if entry.stock_movement_id:
        movement = entry.stock_movement
        if not entry.item_id or movement.quantity >= 0:
            raise ValidationError("Mouvement de stock incoherent : correction manuelle requise.")
        reversal = stock_services.receive(
            item=movement.item, warehouse=movement.warehouse,
            quantity=-movement.quantity, unit_cost=movement.unit_cost,
            user=user, document=movement.number,
            reason=f"Correction maintenance n°{entry.pk} : {reason}"[:255],
        )
    entry.cancelled_at = timezone.now()
    entry.cancelled_by = user
    entry.cancellation_reason = reason
    entry.reversal_movement = reversal
    entry.save(update_fields=[
        "cancelled_at", "cancelled_by", "cancellation_reason", "reversal_movement", "updated_at",
    ])
    log_action(AuditLog.Action.UPDATE, request=request, user=user, obj=entry,
               changes={"Annulation administrative": ["", reason],
                        "Mouvement correctif": ["", reversal.number if reversal else "sans piece"]})
    return entry


@transaction.atomic
def cancel_reading(reading_id, *, user, reason, request=None):
    require_correction_admin(user)
    reason = _reason(reason)
    try:
        reading = MeterReading.objects.select_for_update().select_related("meter", "meter__equipment").get(pk=reading_id)
    except MeterReading.DoesNotExist as exc:
        raise PermissionDenied from exc
    if reading.tenant_id != user.tenant_id:
        raise PermissionDenied
    meter = Meter.objects.select_for_update().get(pk=reading.meter_id)
    if reading.cancelled_at:
        raise ValidationError("Ce releve a deja ete annule.")
    reading.cancelled_at = timezone.now()
    reading.cancelled_by = user
    reading.cancellation_reason = reason
    reading.save(update_fields=["cancelled_at", "cancelled_by", "cancellation_reason", "updated_at"])
    last = MeterReading.objects.filter(meter=meter, cancelled_at__isnull=True).order_by("-reading_at", "-pk").first()
    meter.current_value = last.value if last else 0
    meter.last_reading_at = last.reading_at if last else None
    meter.save(update_fields=["current_value", "last_reading_at", "updated_at"])
    log_action(AuditLog.Action.UPDATE, request=request, user=user, obj=reading,
               changes={"Annulation administrative": ["", reason],
                        "Compteur recalcule": ["", str(meter.current_value)]})
    return reading
