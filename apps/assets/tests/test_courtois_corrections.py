"""Annulation administrative : ne jamais perdre la trace ni desordonner le stock."""
from decimal import Decimal
from datetime import timedelta
import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.assets.corrections import cancel_maintenance, cancel_reading
from apps.assets.models import EquipmentMaintenance, Meter, MeterReading
from apps.assets.services import record_reading
from apps.core.tenancy import tenant_context
from apps.inventory.models import StockLevel, StockMovement
from apps.inventory.tests.test_inventory import stock_a


@pytest.mark.django_db
def test_admin_maintenance_cancellation_reverses_parts_and_hides_from_mobile(client, stock_a):
    s = stock_a
    client.force_login(s["admin"])
    from apps.inventory import services as stock
    with tenant_context(s["tenant"]):
        meter_before = StockLevel.objects.get(item=s["item"], warehouse=s["main"]).quantity
        issue = stock.issue(item=s["item"], warehouse=s["main"], quantity=1, user=s["admin"],
                            reason="Vidange", equipment=s["equipment"])
        row = EquipmentMaintenance.objects.create(
            equipment=s["equipment"], performed_on=timezone.localdate(), kind="oil",
            description="Huile et filtre", item=s["item"], quantity=1,
            stock_movement=issue, created_by=s["admin"],
        )
        result = cancel_maintenance(row.pk, user=s["admin"], reason="Mauvaise machine")
        assert result.cancelled_at
        assert result.reversal_movement
        assert result.reversal_movement.quantity == Decimal("1")
        assert StockLevel.objects.get(item=s["item"], warehouse=s["main"]).quantity == meter_before
        with pytest.raises(ValidationError):
            cancel_maintenance(row.pk, user=s["admin"], reason="Encore une fois")
    response = client.get("/api/v1/mobile/maintenance/")
    assert response.status_code == 200
    assert all(x["id"] != row.pk for x in response.json()["results"])


@pytest.mark.django_db
def test_admin_meter_cancellation_recalculates_latest_and_checks_sequence(client, stock_a):
    s = stock_a
    with tenant_context(s["tenant"]):
        meter = Meter.objects.create(equipment=s["equipment"], name="Heures", kind="hours", created_by=s["admin"])
        first = record_reading(meter, 100, reading_at=timezone.now() - timedelta(days=2), user=s["admin"])
        latest = record_reading(meter, 140, reading_at=timezone.now() - timedelta(days=1), user=s["admin"])
        result = cancel_reading(latest.pk, user=s["admin"], reason="Erreur de compteur")
        meter.refresh_from_db()
        assert meter.current_value == 100
        assert meter.last_reading_at == first.reading_at
        assert result.cancelled_at is not None
        record_reading(meter, 120, user=s["admin"])
        meter.refresh_from_db()
        assert meter.current_value == 120


@pytest.mark.django_db
def test_unauthorized_corrections_not_accessible(client, stock_a, admin_b):
    s = stock_a
    with tenant_context(s["tenant"]):
        row = EquipmentMaintenance.objects.create(
            equipment=s["equipment"], performed_on=timezone.localdate(), kind="other",
            description="Essai", created_by=s["admin"],
        )
    client.force_login(admin_b)
    with tenant_context(admin_b.tenant):
        with pytest.raises((PermissionDenied, EquipmentMaintenance.DoesNotExist)):
            cancel_maintenance(row.pk, user=admin_b, reason="Autre entreprise")
    response = client.post(reverse("workorders:correction_apply", args=["maintenance", row.pk]),
                           {"reason": "Autre entreprise"})
    assert response.status_code == 403
    client.force_login(s["admin"])
    response = client.get(reverse("workorders:correction_list"))
    assert response.status_code == 200
    response = client.get(reverse("workorders:quick_maintenance"))
    assert response.status_code == 200
