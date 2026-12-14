"""Documents et actions administrateur pour Courtois Terrain."""
from datetime import date

import pytest
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token

from apps.assets.models import Equipment, EquipmentControl
from apps.core.models import Attachment, AuditLog
from apps.core.tenancy import tenant_context
from apps.workorders.models import WorkOrder


@pytest.mark.django_db
def test_machine_documents_authentication_scoping_and_download(client, admin_a, admin_b, equipment_a, equipment_b):
    with tenant_context(admin_a.tenant):
        ct = ContentType.objects.get_for_model(Equipment)
        notice = Attachment.objects.create(
            content_type=ct, object_id=equipment_a.pk, original_name="notice.txt",
            title="Notice technique", category=Attachment.Category.TECHNICAL,
            file=SimpleUploadedFile("notice.txt", b"notice interne", content_type="text/plain"),
            size=14, created_by=admin_a,
        )
        vgp = EquipmentControl.objects.create(
            equipment=equipment_a, kind=EquipmentControl.Kind.VGP,
            performed_on=date(2026, 12, 14), result=EquipmentControl.Result.OBSERVATIONS,
            inspector="Controleur interne", created_by=admin_a,
        )
    listing = f"/api/v1/mobile/equipements/{equipment_a.pk}/documents/"
    download = f"/api/v1/mobile/documents/{notice.pk}/fichier/"
    assert client.get(listing).status_code in (401, 403)
    token = Token.objects.create(user=admin_a)
    result = client.get(listing, HTTP_AUTHORIZATION=f"Token {token.key}")
    assert result.status_code==200,result.content
    names=[row["title"] for row in result.json()["results"]]
    assert "Notice technique" in names
    assert any("Verification" in name or "VGP" in name or "périodique" in name for name in names)
    assert client.get(download, HTTP_AUTHORIZATION=f"Token {token.key}").status_code == 200
    report_path = f"/api/v1/mobile/controles/{vgp.pk}/rapport/"
    assert client.get(report_path, HTTP_AUTHORIZATION=f"Token {token.key}").status_code == 200

    client.force_login(admin_a)
    web_report = reverse("assets:equipment_control_pdf", kwargs={"pk": vgp.pk})
    assert web_report in client.get(f"{equipment_a.get_absolute_url()}?onglet=documents").content.decode()

    client.force_login(admin_b)
    assert client.get(listing).status_code==404
    assert client.get(download).status_code==404


@pytest.mark.django_db
def test_admin_retire_equipment_retains_history(client, admin_a, equipment_a):
    client.force_login(admin_a)
    url=reverse("assets:equipment_admin_action",args=[equipment_a.pk,"retire"])
    assert client.get(url).status_code==405
    response=client.post(url,{"reason":"Materiel vendu"})
    assert response.status_code==302
    with tenant_context(admin_a.tenant):
        equipment_a.refresh_from_db()
        assert equipment_a.status==Equipment.Status.RETIRED
        assert AuditLog.objects.filter(action=AuditLog.Action.UPDATE,object_id=str(equipment_a.pk)).exists()


@pytest.mark.django_db
def test_admin_cannot_purge_used_equipment(client, admin_a, equipment_a):
    client.force_login(admin_a)
    with tenant_context(admin_a.tenant):
        EquipmentControl.objects.create(equipment=equipment_a,kind="vgp",
           performed_on=date(2026,12,14),result="observations",created_by=admin_a)
    url=reverse("assets:equipment_admin_action",args=[equipment_a.pk,"purge"])
    response=client.post(url,{"reason":"Doublon avec historique","confirmation":equipment_a.code})
    assert response.status_code==302
    with tenant_context(admin_a.tenant):
        assert Equipment.objects.filter(pk=equipment_a.pk).exists()


@pytest.mark.django_db
def test_non_admin_and_cross_tenant_cannot_retire(client, admin_b, equipment_a):
    client.force_login(admin_b)
    url=reverse("assets:equipment_admin_action",args=[equipment_a.pk,"retire"])
    assert client.post(url,{"reason":"Tentative externe"}).status_code in (403,404)


@pytest.mark.django_db
def test_admin_can_cancel_open_intervention_in_corrections(client, admin_a, equipment_a):
    with tenant_context(admin_a.tenant):
        wo=WorkOrder.objects.create(
            number="OT-TEST-001",equipment=equipment_a,title="Erreur de saisie",
            kind=WorkOrder.Kind.CORRECTIVE,status=WorkOrder.Status.TO_PLAN,
            created_by=admin_a,
        )
    client.force_login(admin_a)
    page=client.get(reverse("workorders:correction_list"))
    assert page.status_code==200
    response=client.post(reverse("workorders:correction_apply",args=["workorder",wo.pk]),
                         {"reason":"Erreur de saisie identifiee"})
    assert response.status_code==302
    with tenant_context(admin_a.tenant):
        wo.refresh_from_db()
        assert wo.status==WorkOrder.Status.CANCELLED
        assert wo.cancel_reason


@pytest.mark.django_db
def test_admin_can_delete_unused_blank_equipment_only(client, admin_a, tenant_a):
    from apps.assets.models import EquipmentFamily, Location
    with tenant_context(tenant_a):
        family=EquipmentFamily.objects.create(code="TEMP-F",name="Temporaire")
        location=Location.objects.create(code="TEMP-L",name="Chantier test",kind="site")
        machine=Equipment.objects.create(code="A-SUPPRIMER",designation="Fiche creee par erreur",
                                         family=family,location=location,created_by=admin_a)
        identifier=machine.pk
    client.force_login(admin_a)
    url=reverse("assets:equipment_admin_action",args=[identifier,"purge"])
    assert client.post(url,{"reason":"Erreur de creation","confirmation":"AUTRE-CODE"}).status_code==302
    with tenant_context(tenant_a):
        assert Equipment.objects.filter(pk=identifier).exists()
    assert client.post(url,{"reason":"Erreur de creation","confirmation":"A-SUPPRIMER"}).status_code==302
    with tenant_context(tenant_a):
        assert not Equipment.objects.filter(pk=identifier).exists()
    assert AuditLog.objects.filter(action=AuditLog.Action.DELETE,object_id=str(identifier)).exists()
