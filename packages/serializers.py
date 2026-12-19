
from rest_framework import serializers

from .models import Package, Subscription, SubscriptionQuotaAdjustment

class PackageSerializer(serializers.ModelSerializer):

    class Meta:
        model = Package
        fields = [
            "id",
            "name",
            "description",
            "price",
            "billing_cycle",
            "gig_limit",
            "applicant_limit",
            "student_selection_limit",
            "campaign_limit",
            "storage_limit_mb",
            "feature_flags",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Package name cannot be empty."
            )

        return value

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Package price cannot be negative."
            )

        return value



class SubscriptionSerializer(serializers.ModelSerializer):

    package_name = serializers.CharField(
        source="package.name",
        read_only=True,
    )
    package_price = serializers.DecimalField(
    source="package.price",
    max_digits=10,
    decimal_places=2,
    read_only=True,
    )

    billing_cycle = serializers.CharField(
        source="package.billing_cycle",
        read_only=True,
    )

    brand_name = serializers.CharField(
        source="brand.company_name",
        read_only=True,
    )

    class Meta:
        model = Subscription
        fields = [
            "id",
            "brand",
            "brand_name",
            "package",
            "package_name",
            "package_price",
            "billing_cycle",
            "status",
            "start_at",
            "end_at",
            "gig_limit",
            "applicant_limit",
            "student_selection_limit",
            "campaign_limit",
            "storage_limit_mb",
            "gigs_used",
            "applicants_used",
            "students_selected",
            "campaigns_used",
            "storage_used_mb",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "brand",
            "status",
            "start_at",
            "end_at",
            "gig_limit",
            "applicant_limit",
            "student_selection_limit",
            "campaign_limit",
            "storage_limit_mb",
            "gigs_used",
            "applicants_used",
            "students_selected",
            "campaigns_used",
            "storage_used_mb",
            "created_at",
            "updated_at",
        ]


class SubscriptionQuotaAdjustmentSerializer(
    serializers.ModelSerializer
):

    adjusted_by_email = serializers.EmailField(
        source="adjusted_by.email",
        read_only=True,
    )

    class Meta:
        model = SubscriptionQuotaAdjustment
        fields = [
            "id",
            "subscription",
            "quota_type",
            "amount",
            "reason",
            "adjusted_by",
            "adjusted_by_email",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "adjusted_by",
            "created_at",
        ]

    def validate_amount(self, value):
        if value == 0:
            raise serializers.ValidationError(
                "Adjustment amount cannot be zero."
            )

        return value

    def validate_reason(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Adjustment reason is required."
            )

        return value
