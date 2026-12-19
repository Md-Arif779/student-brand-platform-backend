from django.contrib import admin

# Register your models here.

from django.contrib import admin

from .models import WorkSubmission, SubmissionAttachment


class SubmissionAttachmentInline(admin.TabularInline):
    model = SubmissionAttachment
    extra = 0
    readonly_fields = ("uploaded_at",)
    fields = ("file", "file_name", "uploaded_at")


@admin.register(WorkSubmission)
class WorkSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "contract",
        "submitted_by",
        "version_number",
        "status",
        "submitted_at",
        "reviewed_at",
    )

    list_filter = (
        "status",
        "submitted_at",
        "reviewed_at",
    )

    search_fields = (
        "contract__contract_number",
        "submitted_by__email",
        "description",
        "review_note",
    )

    readonly_fields = (
        "version_number",
        "submitted_at",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "contract",
        "submitted_by",
        "reviewed_by",
    )

    inlines = [SubmissionAttachmentInline]

    ordering = ("-submitted_at",)

    fieldsets = (
        ("Submission Information", {
            "fields": (
                "contract",
                "submitted_by",
                "version_number",
                "description",
                "status",
            )
        }),
        ("Review Information", {
            "fields": (
                "review_note",
                "reviewed_by",
                "reviewed_at",
            )
        }),
        ("Timestamps", {
            "fields": (
                "submitted_at",
                "created_at",
                "updated_at",
            )
        }),
    )


@admin.register(SubmissionAttachment)
class SubmissionAttachmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "submission",
        "file_name",
        "uploaded_at",
    )

    search_fields = (
        "file_name",
        "submission__contract__contract_number",
    )

    list_filter = ("uploaded_at",)

    readonly_fields = ("uploaded_at",)

    list_select_related = ("submission",)
