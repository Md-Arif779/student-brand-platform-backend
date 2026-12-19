from django.urls import path

from .views import (
    PackageListCreateAPIView,
    PackageDetailAPIView,
    BrandSubscriptionListCreateAPIView,
    AdminSubscriptionListAPIView,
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
    path(
    "admin/subscriptions/",
    AdminSubscriptionListAPIView.as_view(),
    name="admin-subscription-list",
),
]