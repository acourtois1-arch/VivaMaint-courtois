"""Entree de synchronisation hors ligne, validations via les services VivaMaint.

Un POST represente une seule commande; le serveur renvoie le resultat stocke
si le meme operation_id est renvoye. La DB et les mutations sont atomiques.
"""
import hashlib
import json
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError, PermissionDenied
from django.core.files.base import ContentFile
from django.http import FileResponse
from django.contrib.contenttypes.models import ContentType
from apps.core.models import Attachment
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.capabilities import MAINTENANCE_WRITE_CAPABILITIES, can_record_maintenance
from apps.accounts.forms import LoginForm
from apps.accounts.spaces import workspace_actor, workspace_data, workspace_login_owner
from rest_framework.authtoken.models import Token
from apps.assets.models import Equipment, EquipmentControl, EquipmentMaintenance, Meter
from apps.assets.vgp_checklists import TEMPLATES, validate_checklist
from apps.assets.services import record_maintenance, record_reading
from apps.core.api import TenantAPIMixin
from apps.core.models import AuditLog
from apps.core.services import log_action
from apps.inventory.models import Item, ItemBarcode, StockLevel, WorkOrderPart, Warehouse
from apps.inventory import services as stock_services
from apps.workorders import services as work_services
from apps.workorders.models import Priority
from .models import MobileOperation


COMMAND_CAPABILITIES = {
    "request.create": "requests.create",
    "control.record": "assets.manage",
    "meter.record": "meters.record",
    "stock.issue": "stock.move",
    "stock.receive": "stock.move",
    "maintenance.record": MAINTENANCE_WRITE_CAPABILITIES,
    "item.create": "inventory.manage",
    "item.update": "inventory.manage",
    "item.archive": "inventory.manage",
}


class OperationSerializer(serializers.Serializer):
    operation_id = serializers.UUIDField()
    kind = serializers.ChoiceField(choices=list(COMMAND_CAPABILITIES))
    payload = serializers.DictField()


class WorkRequestPayload(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    description = serializers.CharField(allow_blank=False, max_length=5000)
    priority = serializers.ChoiceField(choices=Priority.choices, default=Priority.NORMAL)
    production_stopped = serializers.BooleanField(default=False)


class ControlPayload(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    kind = serializers.ChoiceField(choices=EquipmentControl.Kind.choices)
    performed_on = serializers.DateField()
    next_due_on = serializers.DateField(required=False, allow_null=True)
    interval_months = serializers.ChoiceField(choices=[3, 6, 12, 24], required=False, allow_null=True)
    result = serializers.ChoiceField(choices=EquipmentControl.Result.choices)
    inspector = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
    report_reference = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    template_code = serializers.ChoiceField(choices=list(TEMPLATES), required=False, allow_blank=True, default="")
    checklist = serializers.DictField(required=False, default=dict)

    def validate(self, attrs):
        try:
            validate_checklist(attrs.get("template_code", ""), attrs.get("checklist", {}))
        except ValueError as exc:
            raise serializers.ValidationError({"checklist": str(exc)}) from exc
        return attrs


class MeterPayload(serializers.Serializer):
    meter_id = serializers.IntegerField(min_value=1)
    value = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0)
    reading_at = serializers.DateTimeField()
    note = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")


class StockIssuePayload(serializers.Serializer):
    item_id = serializers.IntegerField(min_value=1)
    warehouse_id = serializers.IntegerField(min_value=1)
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=Decimal("0.001"))
    reason = serializers.CharField(max_length=255, allow_blank=False)
    equipment_id = serializers.IntegerField(min_value=1, required=False)


class StockReceivePayload(serializers.Serializer):
    item_id = serializers.IntegerField(min_value=1)
    warehouse_id = serializers.IntegerField(min_value=1)
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=Decimal("0.001"))
    unit_cost = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=0)
    document = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class MaintenancePayload(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    kind = serializers.ChoiceField(choices=EquipmentMaintenance.Kind.choices)
    performed_on = serializers.DateField()
    description = serializers.CharField(allow_blank=False, max_length=5000)
    meter_value = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0,
                                          allow_null=True, required=False)
    item_id = serializers.IntegerField(min_value=1, required=False)
    warehouse_id = serializers.IntegerField(min_value=1, required=False)
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3,
                                        min_value=Decimal("0.001"), required=False)

    def validate(self, attrs):
        supplied = [name in attrs for name in ("item_id", "warehouse_id", "quantity")]
        if any(supplied) and not all(supplied):
            raise serializers.ValidationError(
                {"item_id": "Pour sortir une piece, selectionnez article, magasin et quantite."})
        return attrs


class ItemFields(serializers.Serializer):
    reference = serializers.CharField(max_length=40)
    designation = serializers.CharField(max_length=200)
    brand = serializers.CharField(max_length=100, allow_blank=True, required=False, default="")
    unit = serializers.ChoiceField(choices=Item.Unit.choices, required=False, default=Item.Unit.PIECE)
    unit_price = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=0, required=False,
                                          default=Decimal("0"))
    min_stock = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=0, required=False,
                                         default=Decimal("0"))
    max_stock = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=0,
                                         allow_null=True, required=False, default=None)
    notes = serializers.CharField(max_length=3000, allow_blank=True, required=False, default="")
    barcode = serializers.CharField(max_length=128, allow_blank=True, required=False, default="")

    def validate(self, attrs):
        attrs["reference"] = attrs["reference"].strip().upper()
        attrs["barcode"] = attrs.get("barcode", "").strip()
        if not attrs["reference"] or not attrs["designation"].strip():
            raise serializers.ValidationError("La reference et la designation sont obligatoires.")
        if attrs.get("max_stock") is not None and attrs["max_stock"] < attrs["min_stock"]:
            raise serializers.ValidationError({"max_stock": "Le maximum doit depasser le minimum."})
        return attrs


class ItemUpdatePayload(ItemFields):
    item_id = serializers.IntegerField(min_value=1)
    expected_updated_at = serializers.DateTimeField()


class ItemArchivePayload(serializers.Serializer):
    item_id = serializers.IntegerField(min_value=1)
    expected_updated_at = serializers.DateTimeField()


class EditConflict(APIException):
    status_code = 409
    default_detail = "Cette fiche a change sur le serveur. Synchronisez avant de modifier."


PAYLOAD_SERIALIZERS = {
    "request.create": WorkRequestPayload,
    "control.record": ControlPayload,
    "meter.record": MeterPayload,
    "stock.issue": StockIssuePayload,
    "stock.receive": StockReceivePayload,
    "maintenance.record": MaintenancePayload,
    "item.create": ItemFields,
    "item.update": ItemUpdatePayload,
    "item.archive": ItemArchivePayload,
}


def _sync_barcode(item, value, user):
    """Un seul code-barres principal depuis le mobile, sans effacer les autres."""
    value = value.strip()
    if not value:
        return
    if Item.objects.filter(reference__iexact=value).exclude(pk=item.pk).exists():
        raise DjangoValidationError({"barcode": "Code deja utilise comme reference."})
    clash = ItemBarcode.objects.filter(value__iexact=value).exclude(item=item).first()
    if clash:
        raise DjangoValidationError({"barcode": "Code-barres deja associe a un autre article."})
    if not ItemBarcode.objects.filter(item=item, value__iexact=value).exists():
        barcode = ItemBarcode(item=item, value=value, created_by=user)
        barcode.full_clean()
        barcode.save()


def _item_data(item, payload, *, is_update=False):
    for name in ("reference", "designation", "brand", "unit", "unit_price",
                 "min_stock", "max_stock", "notes"):
        if name in payload:
            setattr(item, name, payload[name])
    if not is_update:
        item.is_active = True
    item.full_clean()


def _assert_fresh(item, expected):
    if item.updated_at != expected:
        raise EditConflict()


def _execute(kind, payload, user):
    if kind == "maintenance.record":
        equipment = get_object_or_404(Equipment, pk=payload["equipment_id"])
        item = warehouse = None
        if "item_id" in payload:
            if not user.has_capability("stock.move"):
                raise PermissionDenied("La sortie de stock exige le droit stock.move.")
            item = get_object_or_404(Item, pk=payload["item_id"], is_active=True)
            warehouse = get_object_or_404(Warehouse, pk=payload["warehouse_id"], is_active=True)
        entry = record_maintenance(
            user=user, equipment=equipment, kind=payload["kind"], performed_on=payload["performed_on"],
            description=payload["description"], meter_value=payload.get("meter_value"),
            item=item, warehouse=warehouse, quantity=payload.get("quantity"),
        )
        return {"object": "maintenance", "id": entry.pk, "equipment_id": equipment.pk,
                "stock_movement_id": entry.stock_movement_id}

    if kind in {"item.create", "item.update", "item.archive"}:
        if kind == "item.create":
            obj = Item(created_by=user)
            _item_data(obj, payload)
            if Item.objects.filter(reference__iexact=obj.reference).exists():
                raise DjangoValidationError({"reference": "Cette reference existe deja."})
            obj.save()
            _sync_barcode(obj, payload.get("barcode", ""), user)
            log_action(AuditLog.Action.CREATE, user=user, obj=obj)
        else:
            obj = get_object_or_404(Item.objects.select_for_update(), pk=payload["item_id"])
            _assert_fresh(obj, payload["expected_updated_at"])
            if kind == "item.update":
                _item_data(obj, payload, is_update=True)
                if Item.objects.filter(reference__iexact=obj.reference).exclude(pk=obj.pk).exists():
                    raise DjangoValidationError({"reference": "Cette reference existe deja."})
                obj.save()
                _sync_barcode(obj, payload.get("barcode", ""), user)
                log_action(AuditLog.Action.UPDATE, user=user, obj=obj)
            else:
                if StockLevel.objects.filter(item=obj, quantity__gt=0).exists():
                    raise DjangoValidationError({"item": "Stock encore positif : vider ou transferer le stock avant archivage."})
                if WorkOrderPart.objects.filter(item=obj, status__in=WorkOrderPart.OPEN_STATUSES).exists():
                    raise DjangoValidationError({"item": "Une demande de piece est encore ouverte sur un ordre de travail."})
                obj.is_active = False
                obj.save(update_fields=["is_active", "updated_at"])
                log_action(AuditLog.Action.UPDATE, user=user, obj=obj,
                           changes={"is_active": ["true", "false"]})
        return {"object": "item", "id": obj.pk, "reference": obj.reference,
                "archived": not obj.is_active}


    if kind == "request.create":
        equipment = get_object_or_404(Equipment, pk=payload["equipment_id"])
        obj = work_services.create_request(
            user=user, equipment=equipment, description=payload["description"],
            priority=payload["priority"], production_stopped=payload["production_stopped"],
        )
        return {"object": "request", "id": obj.pk, "number": obj.number}

    if kind == "control.record":
        equipment = get_object_or_404(Equipment, pk=payload["equipment_id"])
        control = EquipmentControl(
            equipment=equipment,
            kind=payload["kind"],
            performed_on=payload["performed_on"],
            next_due_on=payload.get("next_due_on"),
            interval_months=payload.get("interval_months"),
            result=payload["result"],
            inspector=payload["inspector"],
            report_reference=payload["report_reference"],
            notes=payload["notes"],
            template_code=payload.get("template_code", ""),
            checklist=payload.get("checklist", {}),
            created_by=user,
        )
        control.full_clean()
        control.save()
        log_action(AuditLog.Action.CREATE, user=user, obj=control)
        return {"object": "equipment_control", "id": control.pk, "equipment_id": equipment.pk}

    if kind == "meter.record":
        meter = get_object_or_404(Meter, pk=payload["meter_id"])
        obj = record_reading(
            meter, payload["value"], reading_at=payload["reading_at"],
            user=user, note=payload["note"],
        )
        return {"object": "meter_reading", "id": obj.pk, "meter_id": meter.pk}

    item = get_object_or_404(Item, pk=payload["item_id"], is_active=True)
    warehouse = get_object_or_404(Warehouse, pk=payload["warehouse_id"], is_active=True)
    if kind == "stock.issue":
        equipment = get_object_or_404(Equipment, pk=payload["equipment_id"]) if payload.get("equipment_id") else None
        movement = stock_services.issue(
            item=item, warehouse=warehouse, quantity=payload["quantity"],
            user=user, reason=payload["reason"], equipment=equipment,
        )
    else:
        movement = stock_services.receive(
            item=item, warehouse=warehouse, quantity=payload["quantity"],
            unit_cost=payload["unit_cost"], user=user, document=payload["document"],
            reason=payload["reason"],
        )
    return {"object": "stock_movement", "id": movement.pk, "number": movement.number}


def _mobile_permissions(user):
    return {
        "inventory_manage": user.has_capability("inventory.manage"),
        "stock_move": user.has_capability("stock.move"),
        "maintenance_record": can_record_maintenance(user),
        "inventory_view": user.has_capability("inventory.view"),
        "assets_view": user.has_capability("assets.view"),
        "assets_manage": user.has_capability("assets.manage"),
        "meters_record": user.has_capability("meters.record"),
        "requests_create": user.has_capability("requests.create"),
    }


class MobileProfileView(TenantAPIMixin, APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "options"]

    def get(self, request):
        user = request.user
        if not any(user.has_capability(name) for name in
                   ("assets.view", "inventory.view", "workorders.execute", "assets.manage")):
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)
        return Response(_mobile_user(user))


def _mobile_user(user):
    return {
        "user": {"id": user.pk, "username": user.username,
                 "first_name": user.first_name, "last_name": user.last_name},
        "tenant": user.tenant.code,
        "permissions": _mobile_permissions(user),
        "workspace": workspace_data(user),
    }


def _mobile_session(request, user):
    token, _ = Token.objects.get_or_create(user=user)
    log_action(AuditLog.Action.LOGIN, request=request._request, user=user)
    return Response({"token": token.key, **_mobile_user(user)})


class MobileLoginView(APIView):
    """Connexion des salaries avec les verifications et le blocage VivaMaint."""
    authentication_classes = []
    permission_classes = [AllowAny]
    http_method_names = ["post", "options"]

    def post(self, request):
        username = str(request.data.get("username", "")).strip()
        password = str(request.data.get("password", ""))
        if not username or not password:
            return Response({"detail": "Identifiant et mot de passe requis."}, status=status.HTTP_400_BAD_REQUEST)
        form = LoginForm(request=request._request, data={"username": username, "password": password})
        if not form.is_valid():
            return Response({"detail": "Connexion refusee, verifiez vos identifiants ou le blocage temporaire."},
                            status=status.HTTP_400_BAD_REQUEST)
        user = form.get_user()
        if user.tenant_id is None or not user.is_active or not user.tenant.is_active:
            return Response({"detail": "Compte non autorise."}, status=status.HTTP_403_FORBIDDEN)
        return _mobile_session(request, user)


class MobileWorkspaceSwitchView(TenantAPIMixin, APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ["post", "options"]

    def post(self, request):
        owner = workspace_login_owner(request.user)
        code = request.data.get("code")
        password = request.data.get("password")
        if not isinstance(code, str) or not code or len(code) > 50 or not isinstance(password, str) or not password:
            return Response({"detail": "Dossier et mot de passe requis."}, status=status.HTTP_400_BAD_REQUEST)
        if owner.tenant_id is None:
            raise PermissionDenied
        form = LoginForm(request=request._request, data={"username": owner.username, "password": password})
        if not form.is_valid() or form.get_user().pk != owner.pk:
            return Response({"detail": "Mot de passe incorrect ou compte bloqué."}, status=status.HTTP_403_FORBIDDEN)
        user = workspace_actor(owner, code)
        if user is None:
            raise PermissionDenied
        return _mobile_session(request, user)


class MobileLogoutView(TenantAPIMixin, APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ["post", "options"]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        log_action(AuditLog.Action.LOGOUT, request=request._request, user=request.user)
        return Response({"detail": "Session mobile revoquee."})


class MobileVGPTemplatesView(TenantAPIMixin, APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "options"]

    def get(self, request):
        if not request.user.has_capability("assets.view"):
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)
        return Response(TEMPLATES)


class MobileMaintenanceHistoryView(TenantAPIMixin, APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "options"]

    def get(self, request):
        if not (request.user.has_capability("assets.view") or
                request.user.has_capability("workorders.execute") or
                request.user.has_capability("assets.manage")):
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)
        rows = EquipmentMaintenance.objects.filter(cancelled_at__isnull=True).select_related("equipment", "item").order_by("-performed_on", "-pk")
        equipment = request.query_params.get("equipment")
        if equipment:
            if not equipment.isdigit():
                return Response({"results": [], "next": None})
            rows = rows.filter(equipment_id=int(equipment))
        result = [{
            "id": entry.pk, "equipment": entry.equipment_id,
            "equipment_code": entry.equipment.code,
            "kind": entry.kind, "kind_label": entry.get_kind_display(),
            "performed_on": entry.performed_on.isoformat(),
            "description": entry.description,
            "meter_value": str(entry.meter_value) if entry.meter_value is not None else None,
            "item": entry.item_id,
            "item_reference": entry.item.reference if entry.item else "",
            "quantity": str(entry.quantity) if entry.quantity is not None else None,
            "technician_name": entry.technician_name,
        } for entry in rows[:2000]]
        return Response({"results": result, "next": None})


class MobileEquipmentDocumentsView(TenantAPIMixin, APIView):
    """Liste des notices et rapports autorises d'une machine."""
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "options"]

    def get(self, request, pk):
        if not request.user.has_capability("assets.view"):
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)
        equipment = get_object_or_404(Equipment, pk=pk)
        ct = ContentType.objects.get_for_model(Equipment)
        attachments = Attachment.objects.filter(
            content_type=ct, object_id=equipment.pk
        ).order_by("-created_at")
        rows = [{
            "id": item.pk,
            "kind": "attachment",
            "equipment_id": equipment.pk,
            "title": item.title or item.original_name,
            "filename": item.original_name,
            "category": item.category,
            "size": item.size,
            "url": f"/api/v1/mobile/documents/{item.pk}/fichier/",
        } for item in attachments]
        for control in equipment.controls.all().order_by("-performed_on", "-pk"):
            if control.kind != EquipmentControl.Kind.VGP and not control.report_pdf:
                continue
            rows.append({
                "id": control.pk,
                "kind": "control",
                "equipment_id": equipment.pk,
                "title": f"{control.get_kind_display()} - {control.performed_on:%d/%m/%Y} - {control.get_result_display()}",
                "filename": f"controle-{control.pk}.pdf",
                "category": "report",
                "size": 0,
                "url": f"/api/v1/mobile/controles/{control.pk}/rapport/",
            })
        return Response({"results": rows, "next": None})


class MobileEquipmentDocumentFileView(TenantAPIMixin, APIView):
    """Document servi sous authentification Token, jamais un lien media public."""
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "options"]

    def get(self, request, pk):
        if not request.user.has_capability("assets.view"):
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)
        ct = ContentType.objects.get_for_model(Equipment)
        item = get_object_or_404(Attachment, pk=pk, content_type=ct)
        get_object_or_404(Equipment, pk=item.object_id)
        from pathlib import Path
        import mimetypes
        file_type = mimetypes.guess_type(item.original_name)[0] or "application/octet-stream"
        return FileResponse(item.file.open("rb"), as_attachment=True,
                            filename=Path(item.original_name).name, content_type=file_type)


class MobileControlPDFView(TenantAPIMixin, APIView):
    """PDF de controle lie a une fiche, tenant scoped et sans media public."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]
    http_method_names = ["get", "post", "options"]

    def get(self, request, pk):
        if not request.user.has_capability("assets.view"):
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)
        control = get_object_or_404(EquipmentControl, pk=pk)
        if control.report_pdf:
            return FileResponse(control.report_pdf.open("rb"), as_attachment=True,
                                filename=f"controle-{pk}.pdf", content_type="application/pdf")
        if control.kind == EquipmentControl.Kind.VGP:
            from apps.assets.reports_courtois import generate_internal_vgp_report
            return FileResponse(generate_internal_vgp_report(control), as_attachment=True,
                                filename=f"vgp-interne-{pk}.pdf", content_type="application/pdf")
        return Response({"detail": "Aucun PDF."}, status=status.HTTP_404_NOT_FOUND)

    def post(self, request, pk):
        if not request.user.has_capability("assets.manage"):
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)
        control = get_object_or_404(EquipmentControl, pk=pk)
        incoming = request.FILES.get("file")
        if incoming is None:
            raise serializers.ValidationError({"file": "Fichier PDF requis."})
        if incoming.size > 15 * 1024 * 1024:
            raise serializers.ValidationError({"file": "Le fichier ne doit pas depasser 15 Mo."})
        if incoming.read(5) != b"%PDF-":
            raise serializers.ValidationError({"file": "Seuls les documents PDF sont acceptes."})
        incoming.seek(0)
        digest = hashlib.sha256()
        for chunk in incoming.chunks():
            digest.update(chunk)
        incoming.seek(0)
        checksum = digest.hexdigest()
        if control.report_pdf:
            if control.pdf_checksum == checksum:
                return Response({"id": control.pk, "replayed": True, "pdf_sha256": checksum})
            return Response({"detail": "Un autre rapport PDF est deja associe a ce controle."},
                            status=status.HTTP_409_CONFLICT)
        control.report_pdf.save(f"controle-{pk}.pdf", incoming, save=False)
        control.pdf_checksum = checksum
        try:
            control.full_clean()
            control.save(update_fields=["report_pdf", "pdf_checksum", "updated_at"])
        except DjangoValidationError as exc:
            control.report_pdf.delete(save=False)
            raise serializers.ValidationError(getattr(exc, "message_dict", None) or exc.messages) from exc
        log_action(AuditLog.Action.UPDATE, request=request._request, obj=control,
                   changes={"PDF": ["", checksum]})
        return Response({"id": control.pk, "replayed": False, "pdf_sha256": checksum},
                        status=status.HTTP_201_CREATED)


class MobileOperationView(TenantAPIMixin, APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ["post", "options"]

    def post(self, request):
        if request.user.tenant_id is None:
            return Response({"detail": "Compte sans entreprise."}, status=status.HTTP_403_FORBIDDEN)
        envelope = OperationSerializer(data=request.data)
        envelope.is_valid(raise_exception=True)
        args = envelope.validated_data
        kind = args["kind"]
        required = COMMAND_CAPABILITIES[kind]
        allowed = (any(request.user.has_capability(cap) for cap in required)
                   if isinstance(required, tuple) else request.user.has_capability(required))
        if not allowed:
            return Response({"detail": "Droit insuffisant."}, status=status.HTTP_403_FORBIDDEN)

        payload_serializer = PAYLOAD_SERIALIZERS[kind](data=args["payload"])
        payload_serializer.is_valid(raise_exception=True)
        payload = payload_serializer.validated_data
        fingerprint = hashlib.sha256(
            json.dumps(
                {"kind": kind, "payload": args["payload"]},
                sort_keys=True, ensure_ascii=False, separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        try:
            with transaction.atomic():
                op, created = MobileOperation.objects.select_for_update().get_or_create(
                    operation_id=args["operation_id"],
                    defaults={
                        "kind": kind,
                        "payload_hash": fingerprint,
                        "created_by": request.user,
                    },
                )
                if not created:
                    if op.payload_hash != fingerprint or op.created_by_id != request.user.pk:
                        return Response({"detail": "Identifiant d'operation deja utilise pour une autre commande."},
                                        status=status.HTTP_409_CONFLICT)
                    return Response({"operation_id": str(op.operation_id), "replayed": True, "result": op.result})
                result = _execute(kind, payload, request.user)
                op.result = result
                op.save(update_fields=["result", "updated_at"])
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or exc.messages
            raise serializers.ValidationError(detail) from exc

        return Response(
            {"operation_id": str(op.operation_id), "replayed": False, "result": result},
            status=status.HTTP_201_CREATED,
        )
