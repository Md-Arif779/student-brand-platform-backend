
from django.urls import path

from .views import (
    AdminPayoutCreateAPIView,
    StudentPayoutHistoryAPIView,
    AdminPayoutListAPIView,
    AdminPayoutReviewAPIView,
    AdminPayoutProcessingAPIView,
    AdminPayoutCompletionAPIView,
    AdminPayoutFailureAPIView,
)

urlpatterns = [
    # Student
    path(
        "history/",
        StudentPayoutHistoryAPIView.as_view(),
        name="student-payout-history",
    ),

    # Admin
    path(
        "admin/contracts/<int:contract_id>/create/",
        AdminPayoutCreateAPIView.as_view(),
        name="admin-payout-create",
    ),
    path(
        "admin/",
        AdminPayoutListAPIView.as_view(),
        name="admin-payout-list",
    ),
    path(
        "admin/<int:payout_id>/review/",
        AdminPayoutReviewAPIView.as_view(),
        name="admin-payout-review",
    ),
    path(
        "admin/<int:payout_id>/processing/",
        AdminPayoutProcessingAPIView.as_view(),
        name="admin-payout-processing",
    ),
    path(
        "admin/<int:payout_id>/complete/",
        AdminPayoutCompletionAPIView.as_view(),
        name="admin-payout-completion",
    ),
    path(
        "admin/<int:payout_id>/fail/",
        AdminPayoutFailureAPIView.as_view(),
        name="admin-payout-failure",
    ),
]
