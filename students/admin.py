
from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    StudentProfile,
    StudentVerification,
    University,
)


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "is_active",
        "created_at",
    )
    search_fields = ("name",)
    list_filter = ("is_active",)
    ordering = ("name",)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "full_name",
        "user",
        "location",
        "created_at",
    )
    search_fields = (
        "full_name",
        "user__email",
    )
    list_filter = ("gender",)
    readonly_fields = ("created_at", "updated_at")


class StudentVerificationAdminForm(forms.ModelForm):
    class Meta:
        model = StudentVerification
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()

        status = cleaned_data.get("status")
        rejection_reason = (
            cleaned_data.get("rejection_reason") or ""
        ).strip()

        if (
            status == StudentVerification.Status.REJECTED
            and not rejection_reason
        ):
            self.add_error(
                "rejection_reason",
                "Rejection reason is required when rejecting a request.",
            )

        return cleaned_data


@admin.register(StudentVerification)
class StudentVerificationAdmin(admin.ModelAdmin):
    form = StudentVerificationAdminForm

    list_display = (
        "id",
        "student",
        "university",
        "university_student_id",
        "method",
        "status",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
    )

    search_fields = (
        "student__full_name",
        "student__user__email",
        "university__name",
        "university_student_id",
    )

    list_filter = (
        "status",
        "method",
        "university",
    )

    list_select_related = (
        "student",
        "student__user",
        "university",
        "reviewed_by",
    )

    readonly_fields = (
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    fields = (
        "student",
        "university",
        "department",
        "university_student_id",
        "graduation_year",
        "method",
        "university_email",
        "document",
        "status",
        "rejection_reason",
        "reviewed_by",
        "submitted_at",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    actions = ("approve_selected_requests",)

    @admin.action(description="Approve selected verification requests")
    def approve_selected_requests(self, request, queryset):
        approved_count = 0

        for verification in queryset:
            if verification.status == StudentVerification.Status.APPROVED:
                continue

            verification.status = StudentVerification.Status.APPROVED
            verification.rejection_reason = ""
            verification.reviewed_by = request.user
            verification.reviewed_at = timezone.now()

            verification.save(
                update_fields=[
                    "status",
                    "rejection_reason",
                    "reviewed_by",
                    "reviewed_at",
                    "updated_at",
                ]
            )

            approved_count += 1

        self.message_user(
            request,
            f"{approved_count} verification request(s) approved.",
            messages.SUCCESS,
        )

    def save_model(self, request, obj, form, change):
        previous_status = None

        if change:
            previous_status = (
                StudentVerification.objects
                .filter(pk=obj.pk)
                .values_list("status", flat=True)
                .first()
            )

        if obj.status == StudentVerification.Status.APPROVED:
            if (
                not change
                or previous_status != obj.status
                or not obj.reviewed_at
            ):
                obj.reviewed_by = request.user
                obj.reviewed_at = timezone.now()

            obj.rejection_reason = ""

        elif obj.status == StudentVerification.Status.REJECTED:
            if (
                not change
                or previous_status != obj.status
                or not obj.reviewed_at
            ):
                obj.reviewed_by = request.user
                obj.reviewed_at = timezone.now()

        elif previous_status != obj.status:
            obj.reviewed_by = None
            obj.reviewed_at = None

        super().save_model(request, obj, form, change)
