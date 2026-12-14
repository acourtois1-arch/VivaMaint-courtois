"""Lecture du catalogue et du stock pour le client Android (API v1).

Les lectures utilisent le manager multi-entreprise et les permissions VivaMaint.
Les mouvements de stock ne sont jamais ecrits directement via cette API.
"""
from django.db.models import Prefetch, Q
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.accounts.permissions import HasCapability
from apps.core.api import TenantAPIMixin
from .models import Item, ItemBarcode, StockLevel, StockMovement, Warehouse


class BarcodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemBarcode
        fields = ["id", "value", "label"]


class StockLevelSerializer(serializers.ModelSerializer):
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = StockLevel
        fields = ["id", "warehouse", "warehouse_code", "warehouse_name", "quantity", "bin_location", "updated_at"]


class MobileItemSerializer(serializers.ModelSerializer):
    barcodes = BarcodeSerializer(many=True, read_only=True)
    stock_levels = StockLevelSerializer(many=True, read_only=True)

    class Meta:
        model = Item
        fields = [
            "id", "reference", "designation", "family", "brand", "manufacturer_reference",
            "unit", "is_active", "min_stock", "max_stock", "updated_at", "barcodes", "stock_levels",
        ]


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ["id", "code", "name", "is_active", "updated_at"]


class ItemMobileViewSet(TenantAPIMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [HasCapability]
    read_capability = "inventory.view"
    serializer_class = MobileItemSerializer
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        return (
            Item.objects.filter(is_active=True)
            .prefetch_related("barcodes", Prefetch("stock_levels", queryset=StockLevel.objects.select_related("warehouse")))
            .order_by("reference")
        )

    @action(detail=False, methods=["get"], url_path="resoudre")
    def resolve(self, request):
        code = request.query_params.get("code", "").strip()
        if not code:
            raise NotFound("Le code est obligatoire.")
        item = self.get_queryset().filter(
            Q(reference__iexact=code) | Q(barcodes__value=code)
        ).distinct().first()
        if item is None:
            raise NotFound("Aucun article ne correspond a ce code.")
        return Response(self.get_serializer(item).data)


class WarehouseMobileViewSet(TenantAPIMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [HasCapability]
    read_capability = "inventory.view"
    serializer_class = WarehouseSerializer
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        return Warehouse.objects.filter(is_active=True).order_by("code")
