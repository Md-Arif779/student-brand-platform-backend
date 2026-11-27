from django.urls import path

from .views import (
    PackageListCreateAPIView,
    PackageDetailAPIView,
    BrandSubscriptionListCreateAPIView,
)

urlpatterns = [
    path(
        "",
        PackageListCreateAPIView.as_view(),
        name="package-list-create",
    ),
    path(
        "<int:package_id>/",
        PackageDetailAPIView.as_view(),
        name="package-detail",
    ),
    path(
        "brand/subscriptions/",
        BrandSubscriptionListCreateAPIView.as_view(),
        name="brand-subscriptions",
    ),
]