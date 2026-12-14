"""Verification des grilles internes, controles et PDF mobiles Courtois."""
import io
import json
import uuid

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.assets.models import EquipmentControl
from apps.assets.vgp_checklists import TEMPLATES
from apps.core.tenancy import tenant_context
from apps.inventory.tests.test_inventory import stock_a


def grid(code, state="S"):
    return {key: {"state": state, "note": ""} for key, _label in TEMPLATES[code]["items"]}


@pytest.mark.django_db
def test_vgp_web_form_and_pdf_generation(client, stock_a):
    s = stock_a
    client.force_login(s["admin"])
    response = client.post(reverse("assets:equipment_control_create", args=[s["equipment"].pk]), {
        "kind": "vgp", "template_code": "pemp", "performed_on": "2026-12-14",
        "next_due_on": "2027-06-14", "result": "pass", "inspector": "Verificateur interne",
        "report_reference": "VGP-COURTOIS-1", "checklist_data": json.dumps(grid("pemp")),
        "notes": "Essais effectues",
    })
    assert response.status_code == 302, response.content
    with tenant_context(s["tenant"]):
        control = EquipmentControl.objects.get(report_reference="VGP-COURTOIS-1")
        assert control.template_code == "pemp"
        assert len(control.checklist) == len(TEMPLATES["pemp"]["items"])
    pdf = client.get(reverse("assets:equipment_control_pdf", args=[control.pk]))
    assert pdf.status_code == 200
    assert b"".join(pdf.streaming_content).startswith(b"%PDF-")


@pytest.mark.django_db
def test_vgp_nv_cannot_be_declared_compliant(client, stock_a):
    s = stock_a
    client.force_login(s["admin"])
    response = client.post(reverse("assets:equipment_control_create", args=[s["equipment"].pk]), {
        "kind": "vgp", "template_code": "chariot", "performed_on": "2026-12-14",
        "result": "pass", "checklist_data": json.dumps(grid("chariot", state="NV")),
    })
    assert response.status_code == 200
    with tenant_context(s["tenant"]):
        assert not EquipmentControl.objects.filter(template_code="chariot").exists()


@pytest.mark.django_db
def test_vgp_mobile_command_and_report_upload(client, stock_a, settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    s = stock_a
    client.force_login(s["admin"])
    templates = client.get("/api/v1/mobile/vgp-templates/")
    assert templates.status_code == 200 and "pemp" in templates.json()

    command = {
        "operation_id": str(uuid.uuid4()),
        "kind": "control.record",
        "payload": {
            "equipment_id": s["equipment"].pk, "kind": "vgp",
            "template_code": "pemp", "checklist": grid("pemp"),
            "performed_on": "2026-12-14", "result": "pass",
            "inspector": "Technicien interne", "report_reference": "TEST-API-VGP",
        },
    }
    created = client.post("/api/v1/mobile/operations/", command, content_type="application/json")
    assert created.status_code == 201, created.content
    again = client.post("/api/v1/mobile/operations/", command, content_type="application/json")
    assert again.status_code == 200 and again.json()["replayed"] is True
    pk = created.json()["result"]["id"]
    document = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n%%EOF"
    url = f"/api/v1/mobile/controles/{pk}/rapport/"
    first = client.post(url, {"file": SimpleUploadedFile("ct.pdf", document, content_type="application/pdf")})
    assert first.status_code == 201, first.content
    second = client.post(url, {"file": SimpleUploadedFile("ct.pdf", document, content_type="application/pdf")})
    assert second.status_code == 200 and second.json()["replayed"] is True
    downloaded = client.get(url)
    assert downloaded.status_code == 200
    assert b"".join(downloaded.streaming_content) == document


@pytest.mark.django_db
def test_stock_movement_history_is_tenant_scoped(client, stock_a, admin_b):
    s = stock_a
    client.force_login(s["admin"])
    response = client.get("/api/v1/mobile/mouvements/")
    assert response.status_code == 200
    records = response.json()
    items = records["results"] if isinstance(records, dict) else records
    assert len(items) >= 1
    assert any(line["item_reference"] == s["item"].reference for line in items)
    client.force_login(admin_b)
    response = client.get("/api/v1/mobile/mouvements/")
    assert response.status_code == 200
    records = response.json()
    items = records["results"] if isinstance(records, dict) else records
    assert all(line["item_reference"] != s["item"].reference for line in items)
