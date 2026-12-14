"""API de consultation mobile du magasin."""
from rest_framework.routers import DefaultRouter

from .mobile_api import ItemMobileViewSet, WarehouseMobileViewSet, MobileMovementViewSet

router = DefaultRouter()
router.register("mobile/articles", ItemMobileViewSet, basename="api-mobile-items")
router.register("mobile/magasins", WarehouseMobileViewSet, basename="api-mobile-warehouses")
router.register("mobile/mouvements", MobileMovementViewSet, basename="api-mobile-movements")

urlpatterns = router.urls
