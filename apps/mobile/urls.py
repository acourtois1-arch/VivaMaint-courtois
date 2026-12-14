from django.urls import path

from .api import MobileLoginView, MobileLogoutView, MobileOperationView, MobileControlPDFView, MobileVGPTemplatesView, MobileMaintenanceHistoryView

urlpatterns = [
    path("mobile/login/", MobileLoginView.as_view(), name="api-mobile-login"),
    path("mobile/logout/", MobileLogoutView.as_view(), name="api-mobile-logout"),
    path("mobile/operations/", MobileOperationView.as_view(), name="api-mobile-operations"),
    path("mobile/maintenance/", MobileMaintenanceHistoryView.as_view(), name="api-mobile-maintenance"),
    path("mobile/vgp-templates/", MobileVGPTemplatesView.as_view(), name="api-mobile-vgp-templates"),
    path("mobile/controles/<int:pk>/rapport/", MobileControlPDFView.as_view(), name="api-mobile-control-pdf"),
]
