
from django.urls import path

from .views import (
    GigCategoryListAPIView,
    BrandGigListCreateAPIView,
    BrandGigDetailAPIView,
    BrandGigSubmitAPIView,
    AdminGigModerationAPIView,
    AdminGigPublishPauseAPIView,
    AdminGigDeliverablesUpdateAPIView,
    PublicGigListAPIView,
    PublicGigDetailAPIView,
    StudentGigApplicationListAPIView,
    StudentGigApplyAPIView,
    BrandGigApplicantListAPIView,
    BrandGigApplicantShortlistAPIView,
    BrandGigApplicantEligibilityAPIView,
    AdminGigHiringAPIView,
)


urlpatterns = [

    # Public GIG Categories
    path(
        "categories/",
        GigCategoryListAPIView.as_view(),
        name="gig-category-list",
    ),

    # Brand GIG Management
    path(
        "brand/gigs/",
        BrandGigListCreateAPIView.as_view(),
        name="brand-gig-list-create",
    ),

    path(
        "brand/gigs/<int:pk>/",
        BrandGigDetailAPIView.as_view(),
        name="brand-gig-detail",
    ),

    path(
        "brand/gigs/<int:pk>/submit/",
        BrandGigSubmitAPIView.as_view(),
        name="brand-gig-submit",
    ),

    # Admin GIG Moderation
    path(
        "admin/gigs/<int:pk>/moderate/<str:action>/",
        AdminGigModerationAPIView.as_view(),
        name="admin-gig-moderation",
    ),

    # Admin GIG Deliverables Update
    path(
        "admin/gigs/<int:pk>/deliverables/",
        AdminGigDeliverablesUpdateAPIView.as_view(),
        name="admin-gig-deliverables-update",
    ),

    # Admin GIG Publish / Pause
    path(
        "admin/gigs/<int:pk>/<str:action>/",
        AdminGigPublishPauseAPIView.as_view(),
        name="admin-gig-publish-pause",
    ),

    # Public Published GIGs
    path(
        "gigs/",
        PublicGigListAPIView.as_view(),
        name="public-gig-list",
    ),

    path(
        "gigs/<int:pk>/",
        PublicGigDetailAPIView.as_view(),
        name="public-gig-detail",
    ),

    # Student GIG Applications
    path(
        "student/applications/",
        StudentGigApplicationListAPIView.as_view(),
        name="student-gig-application-list",
    ),

    path(
        "gigs/<int:gig_id>/apply/",
        StudentGigApplyAPIView.as_view(),
        name="student-gig-apply",
    ),

    # Brand Applicant Management
    path(
        "brand/gigs/<int:pk>/applications/",
        BrandGigApplicantListAPIView.as_view(),
        name="brand-gig-applicant-list",
    ),

    path(
        "brand/applications/<int:pk>/shortlist/",
        BrandGigApplicantShortlistAPIView.as_view(),
        name="brand-application-shortlist",
    ),

    path(
        "brand/applications/<int:pk>/complete-eligibility/",
        BrandGigApplicantEligibilityAPIView.as_view(),
        name="brand-application-complete-eligibility",
    ),

    # Admin Hiring Decision
    path(
        "admin/applications/<int:pk>/hiring-decision/",
        AdminGigHiringAPIView.as_view(),
        name="admin-application-hiring-decision",
    ),
]
