
from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),

    path(
        "api/v1/",
        include("common.urls"),
    ),

    path(
        "api/v1/auth/",
        include("accounts.urls"),
    ),

    path(
        "api/v1/student/",
        include("students.urls"),
    ),

    path(
        "api/v1/brand/",
        include("brands.urls"),
    ),

    path(
        "api/v1/packages/",
        include("packages.urls"),
    ),

    path(
        "api/v1/",
        include("gigs.urls"),
    ),

    path(
        "api/v1/contracts/",
        include("contracts.urls"),
    ),

    path(
        "api/v1/submissions/",
        include("submissions.urls"),
    ),
]
