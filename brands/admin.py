from django.contrib import admin

# Register your models here.

from django.contrib import admin

from .models import BrandProfile


@admin.register(BrandProfile)
class BrandProfileAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "user",
        "verification_status",
        "submitted_at",
        "reviewed_at",
    )
    list_filter = ("verification_status", "created_at")
    search_fields = (
        "company_name",
        "user__email",
        "contact_person",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "submitted_at",
        "reviewed_at",
    )
