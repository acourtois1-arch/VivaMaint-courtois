from django.urls import reverse

from apps.accounts.spaces import create_space
from apps.core.models import AuditLog
from apps.dashboard.selectors import recent_changes
from conftest import make_user


def test_activity_is_personal_for_other_administrators(client, admin_a, equipment_a, admin_b):
    colleague = make_user(admin_a.tenant, "admin", "collegue")
    owner_entry = AuditLog.objects.create(
        tenant=admin_a.tenant, user=admin_a, action=AuditLog.Action.UPDATE,
        object_type=equipment_a._meta.label, object_id=str(equipment_a.pk), object_repr="Trace privée du propriétaire",
    )
    colleague_entry = AuditLog.objects.create(
        tenant=admin_a.tenant, user=colleague, action=AuditLog.Action.UPDATE,
        object_type=equipment_a._meta.label, object_id=str(equipment_a.pk), object_repr="Trace du collègue",
    )
    foreign_entry = AuditLog.objects.create(
        tenant=admin_b.tenant, user=admin_b, action=AuditLog.Action.UPDATE,
        object_type=equipment_a._meta.label, object_id=str(equipment_a.pk), object_repr="Trace autre entreprise",
    )
    client.force_login(colleague)
    url = reverse("accounts:audit_list")
    activity = client.get(url, {"scope": "folder"})
    assert activity.status_code == 200 and not activity.context["can_view_folder"]
    assert {entry.pk for entry in activity.context["entries"] if entry.action == AuditLog.Action.UPDATE} == {
        colleague_entry.pk,
    }
    assert not client.get(url, {"q": owner_entry.object_repr}).context["entries"]
    assert not client.get(url, {"q": foreign_entry.object_repr}).context["entries"]
    history = client.get(equipment_a.get_absolute_url(), {"onglet": "historique"})
    assert list(history.context["history"]) == [colleague_entry]
    assert recent_changes(colleague) == [colleague_entry]

    client.force_login(admin_a)
    activity = client.get(url, {"action": AuditLog.Action.UPDATE})
    assert list(activity.context["entries"]) == [owner_entry]
    overview = client.get(url, {"scope": "folder", "action": AuditLog.Action.UPDATE})
    assert overview.context["view_folder"]
    assert set(overview.context["entries"]) == {owner_entry, colleague_entry}


def test_folder_overview_follows_the_selected_folder(client, admin_a):
    customer = create_space(admin_a, name="Client", code="client-audit", kind="client")
    local_admin = make_user(customer.tenant, "admin", "admin-client")
    actor_entry = AuditLog.objects.create(tenant=customer.tenant, user=customer.operator, action=AuditLog.Action.UPDATE)
    client_entry = AuditLog.objects.create(tenant=customer.tenant, user=local_admin, action=AuditLog.Action.UPDATE)
    main_entry = AuditLog.objects.create(tenant=admin_a.tenant, user=admin_a, action=AuditLog.Action.UPDATE)
    url = reverse("accounts:audit_list")
    data = {"action": AuditLog.Action.UPDATE}

    client.force_login(local_admin)
    assert list(client.get(url, {**data, "scope": "folder"}).context["entries"]) == [client_entry]

    client.force_login(admin_a)
    assert list(client.get(url, {**data, "scope": "folder"}).context["entries"]) == [main_entry]
    assert client.post(reverse("accounts:space_switch"), {"space": customer.pk}).status_code == 302
    assert list(client.get(url, data).context["entries"]) == [actor_entry]
    assert set(client.get(url, {**data, "scope": "folder"}).context["entries"]) == {actor_entry, client_entry}
