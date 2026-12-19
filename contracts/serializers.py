
from rest_framework import serializers

from .models import Contract


class ContractSerializer(serializers.ModelSerializer):

    brand_name = serializers.CharField(
        source="brand.company_name",
        read_only=True,
    )

    student_name = serializers.CharField(
        source="student.full_name",
        read_only=True,
    )

    gig_title = serializers.CharField(
        source="gig.title",
        read_only=True,
    )

    class Meta:
        model = Contract
        fields = [
            "id",
            "contract_number",
            "gig",
            "gig_title",
            "application",
            "brand",
            "brand_name",
            "student",
            "student_name",
            "title",
            "description",
            "compensation_amount",
            "commission_rate",
            "commission_amount",
            "net_amount",
            "currency",
            "work_start_date",
            "submission_deadline",
            "deliverables_snapshot",
            "terms_and_conditions",
            "status",
            "activated_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields
