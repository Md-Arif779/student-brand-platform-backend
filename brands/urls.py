
# File: backend/brands/urls.py

from django.urls import path

from .views import BrandProfileAPIView

urlpatterns = [
    path(
        "profile/",
        BrandProfileAPIView.as_view(),
        name="brand-profile",
    ),
]


