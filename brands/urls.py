
from django.urls import path

from .views import (
    BrandProfileAPIView,
    BrandVerificationAPIView,
    AdminBrandVerificationListAPIView,
    AdminBrandVerificationReviewAPIView,
)

urlpatterns = [
    path("profile/", BrandProfileAPIView.as_view(), name="brand-profile"),
    path(
        "verification/",
        BrandVerificationAPIView.as_view(),
        name="brand-verification",
    ),
    path(
        "admin/verifications/",
        AdminBrandVerificationListAPIView.as_view(),
        name="admin-brand-verification-list",
    ),
    path(
        "admin/verification/<int:pk>/review/",
        AdminBrandVerificationReviewAPIView.as_view(),
        name="admin-brand-verification-review",
    ),
]

