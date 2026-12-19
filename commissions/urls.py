
from django.urls import path

from .views import AdminCommissionSettingAPIView


urlpatterns = [
    path(
        "settings/",
        AdminCommissionSettingAPIView.as_view(),
        name="admin-commission-settings",
    ),
]
