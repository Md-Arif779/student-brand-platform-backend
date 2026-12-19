
from rest_framework import serializers

from .models import Payout


class PayoutSerializer(serializers.ModelSerializer):

    contract_number = serializers.CharField(
        source="contract.contract_number",
        read_only=True,
    )

    student_id = serializers.IntegerField(
        source="student.id",
        read_only=True,
    )

    class Meta:
        model = Payout
        fields = [
            "id",
            "contract",
            "contract_number",
            "student",
            "student_id",
            "gross_amount",
            "commission_rate",
            "commission_amount",
            "net_amount",
            "currency",
            "payment_method",
            "account_reference",
            "transaction_reference",
            "status",
            "admin_note",
            "requested_at",
            "reviewed_by",
            "reviewed_at",
            "processed_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

class StudentPayoutSerializer(serializers.ModelSerializer):
    contract_number = serializers.CharField(
        source="contract.contract_number",
        read_only=True,
    )

    class Meta:
        model = Payout
        fields = [
            "id",
            "contract",
            "contract_number",
            "gross_amount",
            "commission_rate",
            "commission_amount",
            "net_amount",
            "currency",
            "payment_method",
            "transaction_reference",
            "status",
            "requested_at",
            "processed_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields