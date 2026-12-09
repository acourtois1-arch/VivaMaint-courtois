"""Codes-barres articles et catalogue mobile (tenant + droits)."""
import pytest
from django.urls import reverse

from apps.core.tenancy import tenant_context
from apps.inventory.forms import ItemBarcodeForm, ItemReferenceField
from apps.inventory.models import Item, ItemBarcode
from .test_inventory import stock_a


@pytest.mark.django_db
def test_barcode_is_distinct_from_reference_and_lookup_works(stock_a):
    s = stock_a
    with tenant_context(s["tenant"]):
        barcode = ItemBarcode(item=s["item"], value="3760123456789")
        barcode.full_clean()
        barcode.save()
        assert ItemReferenceField().clean("3760123456789").pk == s["item"].pk
        assert ItemReferenceField().clean(s["item"].reference).pk == s["item"].pk
        assert ItemBarcodeForm({"value": "3760123456789"}).is_valid() is False
        assert ItemBarcodeForm({"value": s["item"].reference}).is_valid() is False


@pytest.mark.django_db
def test_same_barcode_allowed_for_different_tenants(tenant_a, tenant_b):
    with tenant_context(tenant_a):
        a = Item.objects.create(reference="FLT-A", designation="Filtre A")
        ItemBarcode.objects.create(item=a, value="987654321")
    with tenant_context(tenant_b):
        b = Item.objects.create(reference="FLT-B", designation="Filtre B")
        code = ItemBarcode(item=b, value="987654321")
        code.full_clean()
        code.save()


@pytest.mark.django_db
def test_web_barcode_add_is_permission_protected(client, stock_a, technician_a):
    s = stock_a
    url = reverse("inventory:item_barcode_add", args=[s["item"].pk])
    client.force_login(technician_a)
    assert client.post(url, {"value": "BAR-100"}).status_code == 403
    client.force_login(s["admin"])
    assert client.post(url, {"value": "BAR-100"}).status_code == 302
    with tenant_context(s["tenant"]):
        assert ItemBarcode.objects.filter(value="BAR-100", item=s["item"]).exists()


@pytest.mark.django_db
def test_mobile_catalog_and_barcode_resolver_are_read_only(client, stock_a, admin_b):
    s = stock_a
    with tenant_context(s["tenant"]):
        ItemBarcode.objects.create(item=s["item"], value="3700000000001")
    client.force_login(s["admin"])
    catalog = client.get("/api/v1/mobile/articles/")
    assert catalog.status_code == 200
    payload = catalog.json()
    items = payload["results"] if isinstance(payload, dict) else payload
    assert any(i["reference"] == s["item"].reference for i in items)
    found = client.get("/api/v1/mobile/articles/resoudre/", {"code": "3700000000001"})
    assert found.status_code == 200
    assert found.json()["reference"] == s["item"].reference
    assert len(found.json()["barcodes"]) == 1
    assert client.post("/api/v1/mobile/articles/", {"reference": "X"}).status_code in (403, 405)

    client.force_login(admin_b)
    assert client.get("/api/v1/mobile/articles/resoudre/", {"code": "3700000000001"}).status_code == 404
