from uuid import uuid4

from django.test import Client
from django.urls import reverse
from rest_framework.authtoken.models import Token

from apps.accounts.models import ManagedSpace
from apps.accounts.spaces import create_space
from apps.assets.models import EquipmentMaintenance
from apps.core.tenancy import tenant_context
from apps.inventory.models import Warehouse
from conftest import PASSWORD, make_equipment, make_user


def test_owner_creates_folders_and_switches_without_combining_assets_or_stock(client, admin_a, equipment_a):
    client.force_login(admin_a)
    settings_url = reverse("accounts:space_admin")
    result = client.post(settings_url, {
        "name": "Mon matériel privé", "code": "perso-a", "kind": "personal", "is_active": "on",
    })
    assert result.status_code == 302
    personal = ManagedSpace.objects.get(tenant__code="perso-a")
    private_equipment = make_equipment(personal.tenant, "PRIVE-1")
    with tenant_context(admin_a.tenant):
        Warehouse.objects.create(code="PRO", name="Magasin professionnel")
    with tenant_context(personal.tenant):
        Warehouse.objects.create(code="PERSO", name="Magasin privé")
    switch = reverse("accounts:space_switch")
    assert client.post(switch, {"space": personal.pk}).status_code == 302
    assert client.get(private_equipment.get_absolute_url()).status_code == 200
    assert client.get(equipment_a.get_absolute_url()).status_code == 404
    stock = client.get(reverse("api-mobile-warehouses-list"))
    assert stock.status_code == 200
    assert {row["code"] for row in stock.json()["results"]} == {"PERSO"}
    assert client.session["_auth_user_id"] == str(admin_a.pk)
    assert client.post(switch, {}).status_code == 302
    assert client.get(equipment_a.get_absolute_url()).status_code == 200
    assert client.get(private_equipment.get_absolute_url()).status_code == 404


def test_client_can_record_maintenance_only_on_their_own_equipment(client, admin_a, admin_b, equipment_a):
    customer = create_space(admin_a, name="Client Un", code="client-un", kind="client")
    other = create_space(admin_b, name="Client Deux", code="client-deux", kind="client")
    equipment = make_equipment(customer.tenant, "CLIENT-1")
    other_equipment = make_equipment(other.tenant, "CLIENT-2")
    user = make_user(customer.tenant, "client_access", "client-un-compte")
    client.force_login(user)

    assert client.get(reverse("accounts:space_admin")).status_code == 403
    assert client.post(reverse("accounts:space_switch"), {"space": other.pk}).status_code == 403
    assert client.get(reverse("accounts:user_list")).status_code == 403
    assert client.get(equipment_a.get_absolute_url()).status_code == 404
    assert client.get(other_equipment.get_absolute_url()).status_code == 404
    url = reverse("workorders:quick_maintenance_create")
    data = {"kind": "oil", "performed_on": "2026-12-19", "description": "Vidange client"}
    assert client.post(url, {**data, "equipment": other_equipment.pk}).status_code == 200
    assert client.post(url, {**data, "equipment": equipment.pk}).status_code == 302
    with tenant_context(customer.tenant):
        assert EquipmentMaintenance.objects.get().created_by_id == user.pk
    with tenant_context(other.tenant):
        assert not EquipmentMaintenance.objects.exists()

    token = Token.objects.create(user=user)
    headers = {"HTTP_AUTHORIZATION": f"Token {token.key}"}
    mobile = Client()
    operation = reverse("api-mobile-operations")
    payload = {"operation_id": str(uuid4()), "kind": "maintenance.record",
               "payload": {**data, "equipment_id": equipment.pk}}
    assert mobile.post(operation, payload, content_type="application/json", **headers).status_code == 201
    payload["operation_id"] = str(uuid4())
    payload["payload"]["equipment_id"] = equipment_a.pk
    assert mobile.post(operation, payload, content_type="application/json", **headers).status_code == 404


def test_android_switch_requires_the_owner_and_issues_a_tenant_scoped_token(client, admin_a, admin_b, equipment_a):
    customer = create_space(admin_a, name="Premier", code="premier", kind="client")
    other = create_space(admin_b, name="Autre", code="autre-dossier", kind="personal")
    child_equipment = make_equipment(customer.tenant, "PREMIER-1")
    token = Token.objects.create(user=admin_a)
    url = reverse("api-mobile-space-switch")
    headers = {"HTTP_AUTHORIZATION": f"Token {token.key}"}
    assert client.post(url, {"code": "premier", "password": "invalide"}, **headers).status_code == 403
    assert client.post(url, {"code": other.tenant.code, "password": PASSWORD}, **headers).status_code == 403
    selected = client.post(url, {"code": "premier", "password": PASSWORD}, **headers)
    assert selected.status_code == 200
    content = selected.json()
    assert content["workspace"]["current"]["code"] == "premier"
    assert {row["code"] for row in content["workspace"]["choices"]} == {"premier", admin_a.tenant.code}
    scoped_headers = {"HTTP_AUTHORIZATION": f"Token {content['token']}"}
    assert client.get(reverse("api-equipment-detail", args=[child_equipment.pk]), **scoped_headers).status_code == 200
    assert client.get(reverse("api-equipment-detail", args=[equipment_a.pk]), **scoped_headers).status_code == 404
    customer.tenant.is_active = False
    customer.tenant.save(update_fields=["is_active"])
    assert client.get(reverse("api-mobile-profile"), **scoped_headers).status_code in {401, 403}



def test_switch_invalidates_forms_opened_in_the_previous_folder(admin_a):
    client = Client(enforce_csrf_checks=True)
    client.force_login(admin_a)
    personal = create_space(admin_a, name="Privé", code="prive", kind="personal")
    client.get(reverse("dashboard:home"))
    previous = client.cookies["csrftoken"].value
    response = client.post(reverse("accounts:space_switch"), {"space": personal.pk, "csrfmiddlewaretoken": previous})
    assert response.status_code == 302
    assert client.cookies["csrftoken"].value != previous
    assert client.post(reverse("accounts:space_switch"), {"csrfmiddlewaretoken": previous}).status_code == 403
