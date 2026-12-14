"""Entree de synchronisation hors ligne, validations via les services VivaMaint.

Un POST represente une seule commande; le serveur renvoie le resultat stocke
si le meme operation_id est renvoye. La DB et les mutations sont atomiques.
"""
import hashlib
import json
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.base import ContentFile
from django.http import FileResponse
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.forms import LoginForm
from rest_framework.authtoken.models import Token
from apps.assets.models import Equipment, EquipmentControl, Meter
from apps.assets.vgp_checklists import TEMPLATES, validate_checklist
from apps.assets.services import record_reading
from apps.core.api import TenantAPIMixin
from apps.core.models import AuditLog
from apps.core.services import log_action
from apps.inventory.models import Item, Warehouse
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


PAYLOAD_SERIALIZERS = {
    "request.create": WorkRequestPayload,
    "control.record": ControlPayload,
    "meter.record": MeterPayload,
    "stock.issue": StockIssuePayload,
    "stock.receive": StockReceivePayload,
}


def _execute(kind, payload, user):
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
        token, _ = Token.objects.get_or_create(user=user)
        log_action(AuditLog.Action.LOGIN, request=request._request, user=user)
        return Response({
            "token": token.key,
            "user": {"id": user.pk, "username": user.username,
                     "first_name": user.first_name, "last_name": user.last_name},
            "tenant": user.tenant.code,
        })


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
        if not request.user.has_capability(COMMAND_CAPABILITIES[kind]):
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
