
from django.urls import path

from .views import (
    WorkSubmissionCreateAPIView,
    WorkSubmissionListAPIView,
    WorkSubmissionDetailAPIView,
    WorkSubmissionReviewAPIView,
)


urlpatterns = [
    path(
        "contracts/<int:contract_id>/",
        WorkSubmissionCreateAPIView.as_view(),
        name="submission-create",
    ),

    path(
        "",
        WorkSubmissionListAPIView.as_view(),
        name="submission-list",
    ),

    path(
        "<int:submission_id>/",
        WorkSubmissionDetailAPIView.as_view(),
        name="submission-detail",
    ),

    path(
        "<int:submission_id>/review/",
        WorkSubmissionReviewAPIView.as_view(),
        name="submission-review",
    ),
]
