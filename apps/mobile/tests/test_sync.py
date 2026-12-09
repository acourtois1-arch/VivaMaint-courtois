"""Operations mobiles idempotentes, controles de droits et refus de stock negatif."""
import uuid
from decimal import Decimal

import pytest

from apps.assets.models import Meter, MeterReading
from apps.core.tenancy import tenant_context
from apps.inventory.models import StockMovement
from apps.inventory.tests.test_inventory import stock_a
from apps.mobile.models import MobileOperation
from apps.workorders.models import WorkRequest


ENDPOINT = "/api/v1/mobile/operations/"


@pytest.mark.django_db
def test_offline_request_replayed_once(client, stock_a):
    s = stock_a
    client.force_login(s["admin"])
    op = str(uuid.uuid4())
    data = {
        "operation_id": op,
        "kind": "request.create",
        "payload": {
            "equipment_id": s["equipment"].pk,
            "description": "Fuite hydraulique",
            "priority": 2,
            "production_stopped": False,
        },
    }
    first = client.post(ENDPOINT, data, content_type="application/json")
    assert first.status_code == 201, first.content
    second = client.post(ENDPOINT, data, content_type="application/json")
    assert second.status_code == 200
    assert second.json()["replayed"] is True
    assert first.json()["result"] == second.json()["result"]
    with tenant_context(s["tenant"]):
        assert WorkRequest.objects.filter(description="Fuite hydraulique").count() == 1
        assert MobileOperation.objects.filter(operation_id=op).count() == 1


@pytest.mark.django_db
def test_operation_id_cannot_be_reused_with_different_content(client, stock_a):
    s = stock_a
    client.force_login(s["admin"])
    op = str(uuid.uuid4())
    data = {
        "operation_id": op,
        "kind": "request.create",
        "payload": {"equipment_id": s["equipment"].pk, "description": "Panne A", "priority": 3},
    }
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 201
    data["payload"]["description"] = "Panne B"
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 409


@pytest.mark.django_db
def test_stock_issue_deduplicated_and_overdraw_rejected(client, stock_a):
    s = stock_a
    client.force_login(s["admin"])
    data = {
        "operation_id": str(uuid.uuid4()),
        "kind": "stock.issue",
        "payload": {
            "item_id": s["item"].pk,
            "warehouse_id": s["main"].pk,
            "quantity": "2",
            "reason": "Maintenance du parc",
        },
    }
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 201
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 200
    with tenant_context(s["tenant"]):
        assert StockMovement.objects.filter(item=s["item"], kind="issue").count() == 1
    data["operation_id"] = str(uuid.uuid4())
    data["payload"]["quantity"] = "200"
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 400
    with tenant_context(s["tenant"]):
        assert StockMovement.objects.filter(item=s["item"], kind="issue").count() == 1


@pytest.mark.django_db
def test_meter_reading_replayed_once(client, stock_a):
    s = stock_a
    with tenant_context(s["tenant"]):
        meter = Meter.objects.create(equipment=s["equipment"], name="Heures", kind="hours")
    client.force_login(s["admin"])
    data = {
        "operation_id": str(uuid.uuid4()),
        "kind": "meter.record",
        "payload": {
            "meter_id": meter.pk,
            "value": "150.00",
            "reading_at": "2025-01-10T12:00:00Z",
            "note": "Releve terrain",
        },
    }
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 201
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 200
    with tenant_context(s["tenant"]):
        assert MeterReading.objects.filter(meter=meter, value=Decimal("150")).count() == 1


@pytest.mark.django_db
def test_missing_capability_is_refused(client, stock_a, technician_a):
    s = stock_a
    client.force_login(technician_a)
    data = {
        "operation_id": str(uuid.uuid4()),
        "kind": "stock.issue",
        "payload": {"item_id": s["item"].pk, "warehouse_id": s["main"].pk,
                    "quantity": "1", "reason": "Test"},
    }
    assert client.post(ENDPOINT, data, content_type="application/json").status_code == 403


@pytest.mark.django_db
def test_mobile_login_reuses_accounts_and_revokes_token(client, admin_a):
    from conftest import PASSWORD

    bad = client.post("/api/v1/mobile/login/", {"username": "admin_a", "password": "invalide"},
                      content_type="application/json")
    assert bad.status_code == 400
    good = client.post("/api/v1/mobile/login/", {"username": "admin_a", "password": PASSWORD},
                       content_type="application/json")
    assert good.status_code == 200, good.content
    token = good.json()["token"]
    response = client.get("/api/v1/equipements/", HTTP_AUTHORIZATION=f"Token {token}")
    assert response.status_code == 200
    logout = client.post("/api/v1/mobile/logout/", {}, content_type="application/json",
                         HTTP_AUTHORIZATION=f"Token {token}")
    assert logout.status_code == 200
    assert client.get("/api/v1/equipements/", HTTP_AUTHORIZATION=f"Token {token}").status_code in (401, 403)
