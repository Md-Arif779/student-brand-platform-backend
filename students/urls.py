
from django.urls import path

from .views import (
    StudentProfileAPIView,
    UniversityListAPIView,
    DepartmentListAPIView,
    StudentVerificationAPIView,
    StudentEducationListCreateAPIView,
    StudentEducationDetailAPIView,
    InterestListAPIView,
    StudentSkillsInterestsAPIView,
    StudentPortfolioListCreateAPIView,
    StudentPortfolioDetailAPIView,
    StudentSocialProfileListCreateAPIView,
    StudentSocialProfileDetailAPIView,
    StudentProfileMediaAPIView,
    AdminStudentVerificationListAPIView,
    AdminStudentVerificationDetailAPIView,
    AdminStudentVerificationReviewAPIView,
    )

urlpatterns = [
    # Student Profile
    path(
        "profile/",
        StudentProfileAPIView.as_view(),
        name="student-profile",
    ),

    # University Dropdown
    path(
        "universities/",
        UniversityListAPIView.as_view(),
        name="university-list",
    ),

    # Department Dropdown
    path(
        "universities/<int:university_id>/departments/",
        DepartmentListAPIView.as_view(),
        name="department-list",
    ),

    # Student Verification
    path(
        "verification/",
        StudentVerificationAPIView.as_view(),
        name="student-verification",
    ),

    # Student Education List & Create
    path(
        "education/",
        StudentEducationListCreateAPIView.as_view(),
        name="student-education-list-create",
    ),

    # Student Education Detail, Update & Delete
    path(
        "education/<int:education_id>/",
        StudentEducationDetailAPIView.as_view(),
        name="student-education-detail",
    ),
    path(
    "interests/",
    InterestListAPIView.as_view(),
    name="student-interest-list",
    ),

    path(
        "skills-interests/",
        StudentSkillsInterestsAPIView.as_view(),
        name="student-skills-interests",
    ),
    path(
    "portfolio/",
    StudentPortfolioListCreateAPIView.as_view(),
    name="student-portfolio-list-create",
    ),

    path(
        "portfolio/<int:item_id>/",
        StudentPortfolioDetailAPIView.as_view(),
        name="student-portfolio-detail",
    ),
    path(
    "social-profiles/",
    StudentSocialProfileListCreateAPIView.as_view(),
    name="student-social-profile-list-create",
    ),

    path(
        "social-profiles/<int:profile_id>/",
        StudentSocialProfileDetailAPIView.as_view(),
        name="student-social-profile-detail",
    ),
    path(
    "profile-media/",
    StudentProfileMediaAPIView.as_view(),
    name="student-profile-media"
    ),
        # Admin Student Verification Management
    path(
        "admin/verifications/",
        AdminStudentVerificationListAPIView.as_view(),
        name="admin-student-verification-list",
    ),

    path(
        "admin/verifications/<int:verification_id>/",
        AdminStudentVerificationDetailAPIView.as_view(),
        name="admin-student-verification-detail",
    ),

    path(
        "admin/verifications/<int:verification_id>/review/",
        AdminStudentVerificationReviewAPIView.as_view(),
        name="admin-student-verification-review",
    ),
    ]
