from datetime import date

from django.urls import reverse

from apps.assets.models import Equipment, EquipmentControl
from apps.core.tenancy import tenant_context
from conftest import make_equipment


def test_control_deadlines_uses_latest_control_and_keeps_missing_dates_visible(
    client, admin_a, equipment_a, equipment_b,
):
    tenant = admin_a.tenant
    no_control = make_equipment(tenant, "SANS-CONTROLE")
    retired = make_equipment(tenant, "REFORME", status=Equipment.Status.RETIRED)
    second = make_equipment(tenant, "DEUXIEME")
    with tenant_context(tenant):
        first_ct = EquipmentControl.objects.create(
            equipment=equipment_a, kind=EquipmentControl.Kind.CT,
            performed_on=date(2025, 5, 1), next_due_on=date(2026, 5, 1),
        )
        last_ct = EquipmentControl.objects.create(
            equipment=equipment_a, kind=EquipmentControl.Kind.CT,
            performed_on=date(2026, 5, 1), next_due_on=date(2028, 5, 1),
        )
        middle_ct = EquipmentControl.objects.create(
            equipment=second, kind=EquipmentControl.Kind.CT,
            performed_on=date(2026, 1, 1), next_due_on=date(2027, 1, 1),
        )
        vgp = EquipmentControl.objects.create(
            equipment=equipment_a, kind=EquipmentControl.Kind.VGP,
            performed_on=date(2026, 5, 2), next_due_on=date(2026, 11, 2),
        )
    with tenant_context(equipment_b.tenant):
        EquipmentControl.objects.create(
            equipment=equipment_b, kind=EquipmentControl.Kind.CT,
            performed_on=date(2026, 1, 1), next_due_on=date(2027, 1, 1),
        )

    client.force_login(admin_a)
    url = reverse("assets:control_deadlines")
    response = client.get(url)
    assert response.status_code == 200
    rows = response.context["rows"]
    assert [item for item, _ in rows] == [equipment_a, second, no_control]
    assert rows[0][1] == [last_ct, vgp, None]
    assert first_ct not in rows[0][1]
    assert rows[-1][1] == [None, None, None]

    assert client.get(url, {"type": "ct"}).context["rows"] == [(second, [middle_ct]), (equipment_a, [last_ct])]
    assert client.get(url, {"type": "ct", "sens": "desc"}).context["rows"] == [(equipment_a, [last_ct]), (second, [middle_ct])]
    assert client.get(url, {"type": "vgp"}).context["rows"] == [(equipment_a, [vgp])]
    assert retired in [item for item, _ in client.get(url, {"reformes": "1"}).context["rows"]]
