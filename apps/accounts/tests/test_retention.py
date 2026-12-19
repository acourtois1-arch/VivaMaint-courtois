from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token

from apps.accounts.models import ManagedSpace, User
from apps.accounts.spaces import create_space
from apps.assets.models import Equipment
from apps.core.models import Tenant
from apps.core.retention import run_retention
from apps.core.tenancy import tenant_context
from apps.inventory.models import Warehouse
from conftest import make_equipment, make_user


def test_admin_rights_are_local_and_only_owner_can_manage_the_folders(client, admin_a, equipment_a, technician_a):
    customer = create_space(admin_a, name="Client", code="client-admin", kind="client")
    personal = create_space(admin_a, name="Personnel", code="perso-admin", kind="personal")
    customer_equipment = make_equipment(customer.tenant)
    personal_equipment = make_equipment(personal.tenant)
    colleague = make_user(admin_a.tenant, "admin", "collegue")
    client_admin = make_user(customer.tenant, "admin", "admin-client")
    admin_url = reverse("accounts:space_admin")
    switch_url = reverse("accounts:space_switch")
    users_url = reverse("accounts:user_list")

    for user, visible, hidden in (
        (technician_a, equipment_a, (customer_equipment, personal_equipment)),
        (colleague, equipment_a, (customer_equipment, personal_equipment)),
        (client_admin, customer_equipment, (equipment_a, personal_equipment)),
    ):
        client.force_login(user)
        assert client.get(visible.get_absolute_url()).status_code == 200
        assert all(client.get(e.get_absolute_url()).status_code == 404 for e in hidden)
        assert client.get(admin_url).status_code == 403
        assert client.post(switch_url, {"space": customer.pk}).status_code == 403

    client.force_login(colleague)
    assert client.get(users_url).status_code == 200
    assert client.get(reverse("accounts:user_update", args=[admin_a.pk])).status_code == 404
    assert client.post(reverse("accounts:user_password", args=[admin_a.pk]), {
        "new_password1": "Un-autre-mot-de-passe", "new_password2": "Un-autre-mot-de-passe",
    }).status_code == 404
    client.force_login(client_admin)
    assert client.get(users_url).status_code == 200
    assert client.get(reverse("accounts:user_update", args=[colleague.pk])).status_code == 404


def test_client_trash_blocks_tokens_restores_and_purges_only_that_client(client, admin_a, equipment_a):
    customer = create_space(admin_a, name="Client", code="client-purge", kind="client")
    personal = create_space(admin_a, name="Personnel", code="perso-purge", kind="personal")
    equipment = make_equipment(customer.tenant)
    user = make_user(customer.tenant, "admin", "client-a-purger")
    token = Token.objects.create(user=user)
    headers = {"HTTP_AUTHORIZATION": f"Token {token.key}"}
    profile_url = reverse("api-mobile-profile")
    other_file = default_storage.save(f"tenant_{personal.tenant_id}/a.pdf", ContentFile(b"ailleurs"))
    obsolete_file = default_storage.save(f"tenant_{customer.tenant_id}/archives/b.pdf", ContentFile(b"orphelin"))
    with tenant_context(customer.tenant):
        Warehouse.objects.create(code="MAG", name="Magasin")

    mobile = Client()
    assert mobile.get(profile_url, **headers).status_code == 200
    client.force_login(admin_a)
    trash_url = reverse("accounts:space_retention", args=[customer.pk, "trash"])
    restore_url = reverse("accounts:space_retention", args=[customer.pk, "restore"])
    trash_data = {"delay": "30", "confirmation": customer.tenant.code}
    assert client.post(trash_url, {**trash_data, "confirmation": "autre"}).status_code == 302
    assert ManagedSpace.objects.get(pk=customer.pk).purge_at is None
    assert client.post(trash_url, trash_data).status_code == 302
    customer.refresh_from_db()
    assert timezone.now() + timedelta(days=29) < customer.purge_at <= timezone.now() + timedelta(days=30)
    assert not customer.tenant.is_active
    assert mobile.get(profile_url, **headers).status_code in {401, 403}
    assert client.get(reverse("accounts:space_edit", args=[customer.pk])).status_code == 404
    assert client.post(reverse("accounts:space_retention", args=[personal.pk, "trash"]), trash_data).status_code == 404
    run_retention(now=customer.purge_at - timedelta(seconds=1))
    assert Tenant.objects.filter(pk=customer.tenant_id).exists()

    assert client.post(restore_url).status_code == 302
    assert mobile.get(profile_url, **headers).status_code == 200
    assert client.post(trash_url, trash_data).status_code == 302
    customer.refresh_from_db()
    run_retention(now=customer.purge_at)
    assert not Tenant.objects.filter(pk=customer.tenant_id).exists()
    assert not User.objects.filter(pk__in=[user.pk, customer.operator_id]).exists()
    assert not Token.objects.filter(pk=token.pk).exists()
    assert not Equipment.all_tenants.filter(pk=equipment.pk).exists()
    assert not Warehouse.all_tenants.filter(tenant_id=customer.tenant_id).exists()
    assert not default_storage.exists(obsolete_file)
    assert default_storage.exists(other_file)
    assert Equipment.all_tenants.filter(pk=equipment_a.pk).exists()
    assert Tenant.objects.filter(pk=personal.tenant_id).exists()
