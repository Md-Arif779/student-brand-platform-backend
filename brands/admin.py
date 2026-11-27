
from django.contrib import admin

from .models import BrandProfile


@admin.register(BrandProfile)
class BrandProfileAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "user",
        "industry",
        "contact_person",
        "contact_phone",
        "created_at",
    )

    search_fields = (
        "company_name",
        "user__email",
        "contact_person",
        "industry",
    )

    list_filter = (
        "industry",
        "created_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
    ("Account Information", {
        "fields": ("user",),
    }),

    ("Company Information", {
        "fields": (
            "company_name",
            "logo",
            "cover_image",
            "description",
            "website",
            "industry",
        ),
    }),

    ("Contact Information", {
        "fields": (
            "contact_person",
            "contact_phone",
            "business_address",
        ),
    }),

    ("Additional Business Information", {
        "fields": (
            "company_email",
            "company_size",
            "founded_year",
            "company_type",
            "country",
            "city",
            "facebook_url",
            "linkedin_url",
        ),
    }),

    ("Timestamps", {
        "fields": (
            "created_at",
            "updated_at",
        ),
    }),
)