"""Parc roulant, controles CT/VGP, interface web et synchronisation mobile."""
import uuid
from datetime import date

import pytest
from django.urls import reverse

from apps.assets.models import EquipmentControl
from apps.core.tenancy import tenant_context
from apps.inventory.tests.test_inventory import stock_a


@pytest.mark.django_db
def test_vehicle_metadata_and_web_control_entry(client, stock_a):
    s = stock_a
    client.force_login(s["admin"])
    eq = s["equipment"]
    url = reverse("assets:equipment_update", args=[eq.pk])
    data = {
        "code": eq.code, "designation": eq.designation,
        "family": eq.family_id, "location": eq.location_id,
        "status": eq.status, "criticality": eq.criticality,
        "asset_kind": "vehicle", "registration_plate": "AB-123-CD",
        "vin": "VF123456789012345", "first_registration": "2022-05-01",
        "required_hours_per_day": "16", "operating_days_per_week": "6",
    }
    assert client.post(url, data).status_code == 302
    with tenant_context(s["tenant"]):
        eq.refresh_from_db()
        assert eq.registration_plate == "AB-123-CD"
        assert eq.asset_kind == "vehicle"

    control_url = reverse("assets:equipment_control_create", args=[eq.pk])
    response = client.post(control_url, {
        "kind": "ct", "performed_on": "2026-10-01", "next_due_on": "2027-10-01",
        "result": "pass", "inspector": "Centre de controle",
        "report_reference": "CT-101",
    })
    assert response.status_code == 302, response.content
    with tenant_context(s["tenant"]):
        assert EquipmentControl.objects.filter(equipment=eq, kind="ct", report_reference="CT-101").exists()
    assert client.get(reverse("assets:equipment_detail", args=[eq.pk])).status_code == 200


@pytest.mark.django_db
def test_regulatory_control_mobile_replay_and_tenant_isolation(client, stock_a, admin_b):
    s = stock_a
    client.force_login(s["admin"])
    op = str(uuid.uuid4())
    data = {
        "operation_id": op,
        "kind": "control.record",
        "payload": {
            "equipment_id": s["equipment"].pk,
            "kind": "vgp",
            "performed_on": "2026-11-20",
            "next_due_on": "2027-05-20",
            "result": "pass",
            "report_reference": "VGP-2026-001",
        },
    }
    path = "/api/v1/mobile/operations/"
    assert client.post(path, data, content_type="application/json").status_code == 201
    assert client.post(path, data, content_type="application/json").status_code == 200
    with tenant_context(s["tenant"]):
        assert EquipmentControl.objects.filter(report_reference="VGP-2026-001").count() == 1
    assert client.get("/api/v1/controles/").status_code == 200
    client.force_login(admin_b)
    foreign = client.get("/api/v1/controles/")
    assert foreign.status_code == 200
    payload = foreign.json()
    rows = payload["results"] if isinstance(payload, dict) else payload
    assert not any(c["report_reference"] == "VGP-2026-001" for c in rows)
