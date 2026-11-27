
from django import forms
from django.contrib import admin, messages
from django.utils import timezone

from .models import (
    University,
    Department,
    StudentProfile,
    StudentEducation,
    StudentVerification,
    Interest,
    PortfolioItem,
    StudentSocialProfile,
    ProfileMedia,
    )


# =====================================================
# University Admin
# =====================================================
@admin.register(Interest)
class InterestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "slug",
        "is_active",
        "created_at",
    )

    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("name",)

@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "is_active",
        "created_at",
    )

    list_filter = ("is_active",)

    search_fields = ("name",)

    ordering = ("name",)


# =====================================================
# Department Admin
# =====================================================

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "university",
        "is_active",
        "created_at",
    )

    list_filter = (
        "university",
        "is_active",
    )

    search_fields = (
        "name",
        "university__name",
    )

    ordering = (
        "university__name",
        "name",
    )


# =====================================================
# Student Education Inline
# =====================================================

class StudentEducationInline(admin.TabularInline):

    model = StudentEducation

    extra = 0


# =====================================================
# Student Profile Admin
# =====================================================

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "user",
        "location",
        "created_at",
    )

    search_fields = (
        "full_name",
        "user__email",
    )

    ordering = ("-created_at",)

    inlines = [StudentEducationInline]


# =====================================================
# Student Education Admin
# =====================================================

@admin.register(StudentEducation)
class StudentEducationAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "education_type",
        "institution_name",
        "university",
        "department",
        "is_current",
    )

    list_filter = (
        "education_type",
        "is_current",
        "university",
    )

    search_fields = (
        "student__full_name",
        "institution_name",
        "university__name",
        "department__name",
    )


# =====================================================
# Student Verification Admin Form
# =====================================================

class StudentVerificationAdminForm(forms.ModelForm):

    class Meta:
        model = StudentVerification
        fields = "__all__"

    def clean(self):

        cleaned_data = super().clean()

        status = cleaned_data.get("status")
        rejection_reason = cleaned_data.get("rejection_reason")

        if status == "REJECTED":

            if not rejection_reason or not rejection_reason.strip():

                self.add_error(
                    "rejection_reason",
                    "Rejection reason is required when rejecting a verification."
                )

        return cleaned_data


# =====================================================
# Student Verification Admin
# =====================================================

@admin.register(StudentVerification)
class StudentVerificationAdmin(admin.ModelAdmin):

    form = StudentVerificationAdminForm

    list_display = (
        "student",
        "university",
        "department",
        "method",
        "status",
        "reviewed_by",
        "submitted_at",
        "reviewed_at",
    )

    list_filter = (
        "status",
        "method",
        "university",
    )

    search_fields = (
        "student__full_name",
        "university__name",
        "university_student_id",
    )

    readonly_fields = (
        "submitted_at",
        "reviewed_at",
        "reviewed_by",
        "created_at",
        "updated_at",
    )

    actions = [
        "approve_selected",
        "reject_selected",
    ]

    # -------------------------------------------------
    # Approve Verification
    # -------------------------------------------------

    @admin.action(
        description="Approve selected verification requests"
    )
    def approve_selected(self, request, queryset):

        count = 0

        for verification in queryset:

            if verification.status == "APPROVED":
                continue

            verification.status = "APPROVED"

            verification.rejection_reason = ""

            verification.reviewed_by = request.user

            verification.reviewed_at = timezone.now()

            verification.save()

            count += 1

        self.message_user(
            request,
            f"{count} verification request(s) approved successfully.",
            messages.SUCCESS,
        )

    # -------------------------------------------------
    # Reject Verification
    # -------------------------------------------------

    @admin.action(
        description="Reject selected verification requests"
    )
    def reject_selected(self, request, queryset):

        count = 0
        skipped = 0

        for verification in queryset:

            if verification.status == "REJECTED":
                continue

            if (
                not verification.rejection_reason
                or not verification.rejection_reason.strip()
            ):
                skipped += 1
                continue

            verification.status = "REJECTED"

            verification.reviewed_by = request.user

            verification.reviewed_at = timezone.now()

            verification.save()

            count += 1

        if count:

            self.message_user(
                request,
                f"{count} verification request(s) rejected successfully.",
                messages.SUCCESS,
            )

        if skipped:

            self.message_user(
                request,
                (
                    f"{skipped} request(s) skipped because rejection "
                    "reason was empty. Add a rejection reason first."
                ),
                messages.WARNING,
            )

    # -------------------------------------------------
    # Save Verification
    # -------------------------------------------------

    def save_model(self, request, obj, form, change):

        previous_status = None

        if change:

            previous_status = (
                StudentVerification.objects
                .filter(pk=obj.pk)
                .values_list("status", flat=True)
                .first()
            )

        if obj.status in ("APPROVED", "REJECTED"):

            obj.reviewed_by = request.user

            if previous_status != obj.status or not obj.reviewed_at:

                obj.reviewed_at = timezone.now()

        else:

            obj.reviewed_by = None

            obj.reviewed_at = None

        super().save_model(request, obj, form, change)

# ==========================================
# STUDENT PORTFOLIO ADMIN
# ==========================================

@admin.register(PortfolioItem)
class PortfolioItemAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "title",
        "student",
        "is_featured",
        "is_public",
        "created_at",
    )

    list_filter = (
        "is_featured",
        "is_public",
        "created_at",
    )

    search_fields = (
        "title",
        "description",
        "student__full_name",
    )

    raw_id_fields = ("student",)
    readonly_fields = ("created_at", "updated_at")

# ==========================================
# STUDENT SOCIAL PROFILE ADMIN
# ==========================================

@admin.register(StudentSocialProfile)
class StudentSocialProfileAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "student",
        "platform",
        "url",
        "created_at",
    )

    list_filter = ("platform",)

    search_fields = (
        "student__full_name",
        "url",
    )

    raw_id_fields = ("student",)
    readonly_fields = ("created_at", "updated_at")

# ==========================================
# STUDENT PROFILE MEDIA ADMIN
# ==========================================

@admin.register(ProfileMedia)
class ProfileMediaAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "student",
        "video_duration",
        "created_at",
    )

    search_fields = ("student__full_name",)

    raw_id_fields = ("student",)
    readonly_fields = ("created_at", "updated_at")