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
]