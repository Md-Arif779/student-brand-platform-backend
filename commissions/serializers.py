
from rest_framework import serializers

from .models import CommissionSetting


class CommissionSettingSerializer(serializers.ModelSerializer):

    gig_id = serializers.IntegerField(
        source="gig.id",
        read_only=True,
        allow_null=True,
    )

    scope = serializers.SerializerMethodField()

    class Meta:
        model = CommissionSetting
        fields = [
            "id",
            "gig_id",
            "scope",
            "rate",
            "is_active",
            "created_by",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "gig_id",
            "scope",
            "is_active",
            "created_by",
            "created_at",
        ]

    def get_scope(self, obj):
        if obj.gig_id:
            return f"GIG #{obj.gig_id}"
        return "GLOBAL"


class CommissionSettingCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = CommissionSetting
        fields = [
            "gig",
            "rate",
        ]

    def validate_rate(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                "Commission rate must be between 0 and 100."
            )
        return value
