from django.contrib import admin

# Register your models here.

from .models import (
    GigCategory,
    Gig,
    GigDeliverable,
    GigModerationHistory,
    GigApplication,
)


@admin.register(GigCategory)
class GigCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "is_active",
        "created_at",
    )
    search_fields = ("name", "slug")
    list_filter = ("is_active",)
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")


class GigDeliverableInline(admin.TabularInline):
    model = GigDeliverable
    extra = 1
    fields = (
        "title",
        "description",
        "quantity",
        "sort_order",
    )


@admin.register(Gig)
class GigAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "brand",
        "category",
        "compensation_amount",
        "status",
        "application_deadline",
        "created_at",
    )

    search_fields = (
        "title",
        "brand__company_name",
        "description",
    )

    list_filter = (
        "status",
        "work_mode",
        "compensation_type",
        "category",
        "created_at",
    )

    readonly_fields = (
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    inlines = [GigDeliverableInline]

    fieldsets = (
        ("Brand & Basic Information", {
            "fields": (
                "brand",
                "category",
                "title",
                "description",
                "requirements",
            )
        }),
        ("Location", {
            "fields": (
                "work_mode",
                "country",
                "city",
                "area",
            )
        }),
        ("Schedule", {
            "fields": (
                "application_deadline",
                "work_start_date",
                "submission_deadline",
            )
        }),
        ("Student Requirements", {
            "fields": (
                "required_students",
                "applicant_limit",
            )
        }),
        ("Compensation", {
            "fields": (
                "compensation_type",
                "compensation_amount",
                "currency",
                "payment_terms",
            )
        }),
        ("Deliverables & Policies", {
            "fields": (
                "deliverables",
                "revision_policy",
                "cancellation_rules",
            )
        }),
        ("Moderation", {
            "fields": (
                "status",
                "reviewer",
                "reviewed_at",
                "moderation_note",
            )
        }),
        ("Timestamps", {
            "fields": (
                "created_at",
                "updated_at",
            )
        }),
    )


@admin.register(GigModerationHistory)
class GigModerationHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "gig",
        "action",
        "performed_by",
        "created_at",
    )

    search_fields = (
        "gig__title",
        "note",
        "performed_by__email",
    )

    list_filter = (
        "action",
        "created_at",
    )

    readonly_fields = (
        "gig",
        "action",
        "performed_by",
        "note",
        "created_at",
    )


@admin.register(GigApplication)
class GigApplicationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "gig",
        "student",
        "status",
        "applied_at",
    )

    list_filter = (
        "status",
        "applied_at",
    )

    search_fields = (
        "gig__title",
        "student__full_name",
        "student__user__email",
    )

    readonly_fields = (
        "gig",
        "student",
        "cover_letter",
        "applied_at",
        "updated_at",
    )

    ordering = ("-applied_at",)
