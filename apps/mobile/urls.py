from django.urls import path

from .api import MobileOperationView

urlpatterns = [
    path("mobile/operations/", MobileOperationView.as_view(), name="api-mobile-operations"),
]
