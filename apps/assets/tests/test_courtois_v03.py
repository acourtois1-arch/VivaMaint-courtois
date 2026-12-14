"""Courtois 0.3 : maintenance terrain, stock lie et fiches articles synchronisees."""
from decimal import Decimal
import uuid

import pytest

from apps.assets.models import EquipmentMaintenance
from apps.core.tenancy import tenant_context
from apps.inventory.models import Item, ItemBarcode, StockMovement
from apps.inventory.tests.test_inventory import stock_a


def send(client, kind, payload, ident=None):
    operation = {"operation_id": ident or str(uuid.uuid4()), "kind": kind, "payload": payload}
    return client.post("/api/v1/mobile/operations/", operation, content_type="application/json")


@pytest.mark.django_db
def test_offline_maintenance_replay_and_atomic_part_consumption(client, stock_a):
    s=stock_a
    client.force_login(s["admin"])
    payload={"equipment_id": s["equipment"].pk, "kind": "oil", "performed_on": "2026-12-14",
             "description": "Vidange filtre a huile", "meter_value": "1800.00",
             "item_id": s["item"].pk, "warehouse_id": s["main"].pk, "quantity": "2"}
    op=str(uuid.uuid4())
    a=send(client,"maintenance.record",payload,op)
    assert a.status_code == 201,a.content
    b=send(client,"maintenance.record",payload,op)
    assert b.status_code == 200 and b.json()["replayed"] is True
    with tenant_context(s["tenant"]):
        entry=EquipmentMaintenance.objects.get(equipment=s["equipment"])
        assert entry.item_id == s["item"].pk
        assert entry.meter_value == Decimal("1800")
        assert entry.stock_movement.kind == StockMovement.Kind.ISSUE
        assert entry.stock_movement.equipment == s["equipment"]
        assert entry.stock_movement.quantity == Decimal("-2")
    response=client.get("/api/v1/mobile/maintenance/")
    assert response.status_code == 200
    assert any(x["description"] == "Vidange filtre a huile" for x in response.json()["results"])


@pytest.mark.django_db
def test_maintenance_no_stock_and_bad_stock_atomic_rollback(client, stock_a):
    s=stock_a
    client.force_login(s["admin"])
    payload={"equipment_id": s["equipment"].pk, "kind": "inspection",
             "performed_on": "2026-12-14", "description": "Controle des niveaux"}
    r=send(client,"maintenance.record",payload)
    assert r.status_code == 201,r.content
    payload["item_id"]=s["item"].pk
    payload["warehouse_id"]=s["main"].pk
    payload["quantity"]="9999"
    r=send(client,"maintenance.record",payload)
    assert r.status_code == 400
    with tenant_context(s["tenant"]):
        assert EquipmentMaintenance.objects.filter(equipment=s["equipment"]).count() == 1


@pytest.mark.django_db
def test_mobile_item_crud_and_concurrency(client, stock_a):
    s=stock_a
    client.force_login(s["admin"])
    data={"reference": "OIL-5W40", "designation": "Huile moteur 5W40",
          "unit": "l", "unit_price": "12.300", "min_stock": "2.000",
          "brand": "Generique", "barcode": "9000123456789"}
    a=send(client,"item.create",data)
    assert a.status_code == 201,a.content
    with tenant_context(s["tenant"]):
        item=Item.objects.get(reference="OIL-5W40")
        assert ItemBarcode.objects.filter(item=item,value="9000123456789").exists()
        version=item.updated_at.isoformat()
    updated={**data,"item_id":item.pk,"expected_updated_at":version,"designation":"Huile 5W40 5L",
             "barcode":"9000123456780"}
    b=send(client,"item.update",updated)
    assert b.status_code == 201,b.content
    conflict=send(client,"item.update",updated)
    assert conflict.status_code == 409,conflict.content
    with tenant_context(s["tenant"]):
        item.refresh_from_db()
        assert item.designation=="Huile 5W40 5L"
        assert ItemBarcode.objects.filter(item=item,value="9000123456780").exists()
        current=item.updated_at.isoformat()
    archived=send(client,"item.archive",{"item_id":item.pk,"expected_updated_at":current})
    assert archived.status_code == 201,archived.content
    with tenant_context(s["tenant"]):
        item.refresh_from_db()
        assert item.is_active is False


@pytest.mark.django_db
def test_archive_rejects_positive_stock_and_is_tenant_scoped(client, stock_a, admin_b):
    s=stock_a
    client.force_login(s["admin"])
    with tenant_context(s["tenant"]):
        item=Item.objects.get(pk=s["item"].pk)
        updated_at=item.updated_at.isoformat()
    attempt=send(client,"item.archive",{"item_id":item.pk,"expected_updated_at":updated_at})
    assert attempt.status_code == 400
    client.force_login(admin_b)
    access=client.get("/api/v1/mobile/maintenance/")
    assert access.status_code == 200
    assert all(x["equipment"] != s["equipment"].pk for x in access.json()["results"])
