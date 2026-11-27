
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, OTPVerification


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):

    list_display = (
        "id",
        "email",
        "phone",
        "role",
        "is_active",
        "is_verified",
        "is_staff",
        "date_joined",
    )

    list_filter = (
        "role",
        "is_active",
        "is_verified",
        "is_staff",
    )

    search_fields = (
        "email",
        "phone",
    )

    ordering = ("-date_joined",)

    readonly_fields = (
        "last_login",
        "date_joined",
        "updated_at",
    )

    fieldsets = (
        ("Account Information", {
            "fields": (
                "email",
                "phone",
                "password",
            ),
        }),
        ("Permissions", {
            "fields": (
                "role",
                "is_active",
                "is_verified",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            ),
        }),
        ("Important Dates", {
            "fields": (
                "last_login",
                "date_joined",
                "updated_at",
            ),
        }),
    )

    add_fieldsets = (
        ("Create User", {
            "classes": ("wide",),
            "fields": (
                "email",
                "phone",
                "role",
                "password1",
                "password2",
                "is_active",
                "is_verified",
                "is_staff",
            ),
        }),
    )


@admin.register(OTPVerification)
class OTPVerificationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "user",
        "purpose",
        "expires_at",
        "is_used",
        "attempts",
        "created_at",
    )

    list_filter = (
        "purpose",
        "is_used",
        "created_at",
    )

    search_fields = (
        "user__email",
        "user__phone",
    )

    readonly_fields = (
        "created_at",
    )

    ordering = ("-created_at",)
