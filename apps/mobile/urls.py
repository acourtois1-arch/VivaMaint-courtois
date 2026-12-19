from django.urls import path

from .api import MobileLoginView, MobileLogoutView, MobileOperationView, MobileControlPDFView, MobileVGPTemplatesView, MobileMaintenanceHistoryView, MobileProfileView, MobileEquipmentDocumentsView, MobileEquipmentDocumentFileView, MobileWorkspaceSwitchView

urlpatterns = [
    path("mobile/login/", MobileLoginView.as_view(), name="api-mobile-login"),
    path("mobile/dossiers/changer/", MobileWorkspaceSwitchView.as_view(), name="api-mobile-space-switch"),
    path("mobile/profile/", MobileProfileView.as_view(), name="api-mobile-profile"),
    path("mobile/logout/", MobileLogoutView.as_view(), name="api-mobile-logout"),
    path("mobile/operations/", MobileOperationView.as_view(), name="api-mobile-operations"),
    path("mobile/maintenance/", MobileMaintenanceHistoryView.as_view(), name="api-mobile-maintenance"),
    path("mobile/equipements/<int:pk>/documents/", MobileEquipmentDocumentsView.as_view(), name="api-mobile-documents"),
    path("mobile/documents/<int:pk>/fichier/", MobileEquipmentDocumentFileView.as_view(), name="api-mobile-document-file"),
    path("mobile/vgp-templates/", MobileVGPTemplatesView.as_view(), name="api-mobile-vgp-templates"),
    path("mobile/controles/<int:pk>/rapport/", MobileControlPDFView.as_view(), name="api-mobile-control-pdf"),
]
