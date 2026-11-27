
from django import forms
from django.contrib import admin

from .models import (
    Package,
    Subscription,
    SubscriptionQuotaAdjustment,
)

from .services import SubscriptionQuotaAdjustmentService


# ==========================================
# PACKAGE ADMIN FORM
# ==========================================

class PackageAdminForm(forms.ModelForm):

    class Meta:
        model = Package
        fields = "__all__"

    def clean_feature_flags(self):
        return self.cleaned_data.get("feature_flags") or {}


# ==========================================
# PACKAGE ADMIN
# ==========================================

@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):

    form = PackageAdminForm

    list_display = (
        "name",
        "price",
        "billing_cycle",
        "gig_limit",
        "is_active",
        "created_at",
    )

    search_fields = ("name",)

    list_filter = (
        "billing_cycle",
        "is_active",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


# ==========================================
# SUBSCRIPTION ADMIN
# ==========================================

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):

    list_display = (
        "brand",
        "package",
        "status",
        "start_at",
        "end_at",
        "created_at",
    )

    search_fields = (
        "brand__company_name",
        "package__name",
    )

    list_filter = (
        "status",
        "package",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


# ==========================================
# SUBSCRIPTION QUOTA ADJUSTMENT FORM
# ==========================================

class SubscriptionQuotaAdjustmentAdminForm(forms.ModelForm):

    class Meta:
        model = SubscriptionQuotaAdjustment
        fields = (
            "subscription",
            "quota_type",
            "amount",
            "reason",
        )

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")

        if amount == 0:
            raise forms.ValidationError(
                "Adjustment amount cannot be zero."
            )

        return amount

    def clean_reason(self):
        reason = self.cleaned_data.get("reason", "").strip()

        if not reason:
            raise forms.ValidationError(
                "Adjustment reason is required."
            )

        return reason

    def clean(self):
        cleaned_data = super().clean()

        subscription = cleaned_data.get("subscription")
        quota_type = cleaned_data.get("quota_type")
        amount = cleaned_data.get("amount")

        quota_field_map = {
            "GIG": "gig_limit",
            "APPLICANT": "applicant_limit",
            "STUDENT_SELECTION": "student_selection_limit",
            "CAMPAIGN": "campaign_limit",
            "STORAGE": "storage_limit_mb",
        }

        if subscription and quota_type and amount is not None:

            field_name = quota_field_map.get(quota_type)

            if field_name:
                current_limit = getattr(
                    subscription,
                    field_name,
                )

                if (
                    current_limit is not None
                    and current_limit + amount < 0
                ):
                    self.add_error(
                        "amount",
                        "Adjustment cannot make the quota negative.",
                    )

        return cleaned_data


# ==========================================
# SUBSCRIPTION QUOTA ADJUSTMENT ADMIN
# ==========================================

@admin.register(SubscriptionQuotaAdjustment)
class SubscriptionQuotaAdjustmentAdmin(admin.ModelAdmin):

    form = SubscriptionQuotaAdjustmentAdminForm

    list_display = (
        "subscription",
        "quota_type",
        "amount",
        "adjusted_by",
        "created_at",
    )

    list_filter = (
        "quota_type",
        "created_at",
    )

    search_fields = (
        "subscription__brand__company_name",
        "reason",
    )

    readonly_fields = (
        "adjusted_by",
        "created_at",
    )

    def save_model(self, request, obj, form, change):

        if change:
            raise forms.ValidationError(
                "Existing quota adjustments cannot be edited."
            )

        adjustment = SubscriptionQuotaAdjustmentService.create_adjustment(
            subscription=obj.subscription,
            quota_type=obj.quota_type,
            amount=obj.amount,
            reason=obj.reason,
            adjusted_by=request.user,
        )

        obj.pk = adjustment.pk
        obj.adjusted_by = adjustment.adjusted_by
        obj.created_at = adjustment.created_at
