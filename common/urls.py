
from django.urls import path

from .views import (
   
    AdminDashboardOverviewAPIView,
)


urlpatterns = [
    
    path(
        "admin/dashboard/overview/",
        AdminDashboardOverviewAPIView.as_view(),
        name="admin-dashboard-overview",
    ),
]
