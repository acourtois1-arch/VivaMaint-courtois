"""VGP : dates de revision, grille grue detaillee et PDF retrocompatible."""
from datetime import date
import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.assets.control_due import next_due_date
from apps.assets.models import EquipmentControl
from apps.assets.vgp_checklists import TEMPLATES, validate_checklist
from apps.core.tenancy import tenant_context
from apps.inventory.tests.test_inventory import stock_a


@pytest.mark.parametrize("when,months,expected",[
    (date(2026,1,31),3,date(2026,4,30)),
    (date(2024,2,29),12,date(2025,2,28)),
    (date(2026,12,14),6,date(2027,6,14)),
    (date(2026,12,14),24,date(2028,12,14)),
])
def test_control_due_month_end(when,months,expected):
    assert next_due_date(when,months)==expected


@pytest.mark.django_db
def test_interval_is_computed_by_server_even_if_client_makes_bad_guess(client, stock_a):
    s=stock_a
    client.force_login(s["admin"])
    payload={"operation_id": "919b5f7c-151a-4f20-a078-3ee10cff60d5",
             "kind": "control.record",
             "payload": {"equipment_id": s["equipment"].pk, "kind": "ct",
                         "performed_on": "2026-01-31", "interval_months": 3,
                         "next_due_on": "2026-02-01", "result": "pass"}}
    r=client.post("/api/v1/mobile/operations/",payload,content_type="application/json")
    assert r.status_code==201,r.content
    with tenant_context(s["tenant"]):
        control=EquipmentControl.objects.get(pk=r.json()["result"]["id"])
        assert control.next_due_on==date(2026,4,30)
        assert control.interval_months==3


def test_crane_grid_separate_state_and_test_are_mandatory():
    code="grue_tour"
    entries={p[0]:{"state":"S","test_state":"SO","note":""} for p in TEMPLATES[code]["items"]}
    validate_checklist(code,entries)
    sample=next(iter(entries))
    del entries[sample]["test_state"]
    with pytest.raises(ValueError):
        validate_checklist(code,entries)
