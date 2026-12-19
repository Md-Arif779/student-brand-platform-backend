
from rest_framework import serializers

from .models import BrandProfile


class BrandProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandProfile
        fields = [
            "id",
            "company_name",
            "logo",
            "cover_image",
            "description",
            "website",
            "industry",
            "contact_person",
            "contact_person_designation",
            "contact_phone",
            "business_address",

            # Additional Business Information
            "company_email",
            "company_size",
            "founded_year",
            "company_type",
            "country",
            "city",
            "facebook_url",
            "linkedin_url",
            "instagram_url",

            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_company_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Company name cannot be empty."
            )

        return value
