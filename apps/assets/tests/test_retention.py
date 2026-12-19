from datetime import date, timedelta

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.urls import reverse
from django.utils import timezone

from apps.assets.models import Equipment, EquipmentControl, EquipmentMaintenance
from apps.core.models import Attachment, AuditLog
from apps.core.retention import run_retention
from apps.core.services import log_action
from apps.core.tenancy import tenant_context
from apps.inventory.models import Item, StockMovement, Warehouse
from apps.workorders.models import WorkOrder
from conftest import make_equipment


def test_scheduled_equipment_purge_removes_records_and_files_but_keeps_stock(
    client, admin_a, equipment_a, equipment_b,
):
    client.force_login(admin_a)
    url = reverse("assets:equipment_admin_action", args=[equipment_a.pk, "schedule_purge"])
    data = {"delay": "365", "confirmation": equipment_a.code}
    assert client.post(url, data).status_code == 302
    equipment_a.refresh_from_db()
    assert equipment_a.purge_at is None

    with tenant_context(admin_a.tenant):
        equipment_a.status = Equipment.Status.RETIRED
        equipment_a.save(update_fields=["status"])
        report = default_storage.save("control_reports/legacy.pdf", ContentFile(b"%PDF-1.4"))
        control = EquipmentControl.objects.create(
            equipment=equipment_a, kind="vgp", performed_on=date.today(), result="pass", report_pdf=report,
        )
        doc = Attachment(content_object=control, original_name="vgp.pdf", file=report)
        doc.save()
        order = WorkOrder.objects.create(
            number="OT-PURGE", equipment=equipment_a, kind=WorkOrder.Kind.CORRECTIVE, title="Entretien",
        )
        item = Item.objects.create(reference="P-1", designation="Filtre")
        warehouse = Warehouse.objects.create(code="MAG", name="Magasin")
        move = StockMovement.objects.create(
            item=item, warehouse=warehouse, equipment=equipment_a, work_order=order, kind="issue",
            quantity=-1, stock_after=1, average_cost_after=1, number="MVT-001",
        )
        EquipmentMaintenance.objects.create(
            equipment=equipment_a, kind="filter", performed_on=date.today(), description="Filtre", stock_movement=move,
        )
        log_action(AuditLog.Action.CREATE, obj=control)
    child = make_equipment(admin_a.tenant, "FILLE", parent=equipment_a)
    assert client.post(url, data).status_code == 302
    equipment_a.refresh_from_db()
    deadline = equipment_a.purge_at
    assert timezone.now() + timedelta(days=364) < deadline <= timezone.now() + timedelta(days=365)
    run_retention(now=deadline - timedelta(seconds=1))
    assert default_storage.exists(report)
    assert Equipment.all_tenants.filter(pk=equipment_a.pk).exists()

    run_retention(now=deadline)
    assert not Equipment.all_tenants.filter(pk=equipment_a.pk).exists()
    assert not EquipmentControl.all_tenants.filter(pk=control.pk).exists()
    assert not WorkOrder.all_tenants.filter(pk=order.pk).exists()
    assert not EquipmentMaintenance.all_tenants.filter(equipment_id=equipment_a.pk).exists()
    assert not Attachment.all_tenants.filter(pk=doc.pk).exists()
    assert not AuditLog.objects.filter(object_type=control._meta.label, object_id=str(control.pk)).exists()
    assert not default_storage.exists(report)
    move.refresh_from_db()
    assert (move.equipment_id, move.work_order_id, move.quantity, move.stock_after) == (None, None, -1, 1)
    child.refresh_from_db()
    assert child.parent_id is None
    assert Equipment.all_tenants.filter(pk=equipment_b.pk).exists()


def test_reactivation_or_cancellation_clears_the_equipment_purge(client, admin_a, equipment_a):
    client.force_login(admin_a)
    url = reverse("assets:equipment_admin_action", args=[equipment_a.pk, "schedule_purge"])
    retire_url = reverse("assets:equipment_change_status", args=[equipment_a.pk])
    data = {"delay": "730", "confirmation": equipment_a.code}
    client.post(retire_url, {"status": "retired"})
    client.post(url, data)
    client.post(reverse("assets:equipment_admin_action", args=[equipment_a.pk, "cancel_purge"]))
    equipment_a.refresh_from_db()
    assert equipment_a.purge_at is None
    client.post(url, data)
    client.post(retire_url, {"status": "in_service"})
    equipment_a.refresh_from_db()
    assert equipment_a.purge_at is None
    client.post(retire_url, {"status": "retired"})
    run_retention(now=timezone.now() + timedelta(days=731))
    assert Equipment.all_tenants.filter(pk=equipment_a.pk).exists()
