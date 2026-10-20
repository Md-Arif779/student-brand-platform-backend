
from rest_framework import serializers

from .models import BrandProfile


class BrandProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandProfile
        fields = [
            "id",
            "company_name",
            "logo",
            "description",
            "website",
            "industry",
            "contact_person",
            "contact_phone",
            "business_address",
            "verification_status",
            "rejection_reason",
            "submitted_at",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "verification_status",
            "rejection_reason",
            "submitted_at",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]



class BrandVerificationReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[
            BrandProfile.VerificationStatus.APPROVED,
            BrandProfile.VerificationStatus.REJECTED,
            BrandProfile.VerificationStatus.RESUBMIT_REQUIRED,
        ]
    )
    rejection_reason = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

