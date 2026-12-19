from rest_framework import serializers
from decimal import Decimal
from .models import Wallet, WalletTransaction, WithdrawalRequest


class WalletTransactionSerializer(serializers.ModelSerializer):

    class Meta:
        model = WalletTransaction
        fields = [
            "id",
            "transaction_type",
            "source",
            "balance_type",
            "amount",
            "balance_after",
            "reference",
            "description",
            "created_at",
        ]
        read_only_fields = fields


class WalletSerializer(serializers.ModelSerializer):

    class Meta:
        model = Wallet
        fields = [
            "id",
            "available_balance",
            "pending_balance",
            "total_earned",
            "total_withdrawn",
            "currency",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminWalletSerializer(serializers.ModelSerializer):
    student_id = serializers.IntegerField(
        source="student.id",
        read_only=True,
    )
    student_name = serializers.CharField(
        source="student.full_name",
        read_only=True,
    )
    student_email = serializers.EmailField(
        source="student.user.email",
        read_only=True,
    )

    class Meta:
        model = Wallet
        fields = [
            "id",
            "student_id",
            "student_name",
            "student_email",
            "available_balance",
            "pending_balance",
            "total_earned",
            "total_withdrawn",
            "withdrawal_reserved_balance",
            "currency",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminWalletAdjustmentSerializer(serializers.Serializer):

    student_id = serializers.IntegerField(min_value=1)

    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )

    action = serializers.ChoiceField(
        choices=["CREDIT", "DEBIT"],
    )

    reference = serializers.CharField(
        max_length=100,
    )

    reason = serializers.CharField(
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate_reference(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "A valid reference is required."
            )

        return value

    def validate_reason(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Adjustment reason is required."
            )

        return value

class WithdrawalRequestCreateSerializer(serializers.Serializer):

    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )

    payment_method = serializers.ChoiceField(
        choices=WithdrawalRequest.PAYMENT_METHOD_CHOICES,
    )

    account_reference = serializers.CharField(
        max_length=255,
        trim_whitespace=True,
    )

    def validate_account_reference(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Payment account details are required."
            )

        return value


class WithdrawalRequestSerializer(serializers.ModelSerializer):

    student_id = serializers.IntegerField(
        source="student.id",
        read_only=True,
    )

    student_name = serializers.CharField(
        source="student.full_name",
        read_only=True,
    )

    class Meta:
        model = WithdrawalRequest
        fields = [
            "id",
            "student_id",
            "student_name",
            "amount",
            "currency",
            "payment_method",
            "account_reference",
            "status",
            "admin_note",
            "transaction_reference",
            "reviewed_by",
            "reviewed_at",
            "processed_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields