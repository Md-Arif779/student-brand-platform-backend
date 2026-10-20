from django.urls import path

from .views import (
    StudentProfileAPIView,
    StudentVerificationAPIView,
    UniversityListAPIView,
)


urlpatterns = [
    path(
        "profile/",
        StudentProfileAPIView.as_view(),
        name="student-profile",
    ),
    path(
        "universities/",
        UniversityListAPIView.as_view(),
        name="university-list",
    ),
    path(
        "verification/",
        StudentVerificationAPIView.as_view(),
        name="student-verification",
    ),
]