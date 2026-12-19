
from rest_framework import serializers

from .models import Payment, Refund


class PaymentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Payment

        fields = [
            "id",
            "payment_type",
            "gateway",
            "tran_id",
            "subscription",
            "gig",
            "amount",
            "currency",
            "status",
            "paid_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class AdminPaymentSerializer(serializers.ModelSerializer):

    brand_name = serializers.SerializerMethodField()
    brand_email = serializers.SerializerMethodField()

    class Meta:
        model = Payment

        fields = [
            "id",
            "payment_type",
            "gateway",
            "tran_id",
            "gateway_transaction_id",
            "validation_id",
            "bank_transaction_id",
            "subscription",
            "gig",
            "brand_name",
            "brand_email",
            "amount",
            "currency",
            "status",
            "verified_at",
            "paid_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_brand_name(self, obj):
        if obj.subscription_id:
            return obj.subscription.brand.company_name

        if obj.gig_id:
            return obj.gig.brand.company_name

        return None

    def get_brand_email(self, obj):
        if obj.subscription_id:
            return obj.subscription.brand.user.email

        if obj.gig_id:
            return obj.gig.brand.user.email

        return None


# ---------------------------------------------------------
# Refund Request Serializer - Brand
# ---------------------------------------------------------

class RefundRequestSerializer(serializers.ModelSerializer):

    class Meta:
        model = Refund

        fields = [
            "id",
            "amount",
            "reason",
        ]


# ---------------------------------------------------------
# Refund Serializer - Brand View
# ---------------------------------------------------------

class RefundSerializer(serializers.ModelSerializer):

    payment_transaction_id = serializers.CharField(
        source="payment.tran_id",
        read_only=True,
    )

    class Meta:
        model = Refund

        fields = [
            "id",
            "payment",
            "payment_transaction_id",
            "amount",
            "reason",
            "status",
            "admin_note",
            "created_at",
            "updated_at",
            "processed_at",
            "completed_at",
        ]

        read_only_fields = fields


# ---------------------------------------------------------
# Admin Refund Serializer
# ---------------------------------------------------------

class AdminRefundSerializer(serializers.ModelSerializer):

    payment_transaction_id = serializers.CharField(
        source="payment.tran_id",
        read_only=True,
    )

    brand_name = serializers.SerializerMethodField()
    brand_email = serializers.SerializerMethodField()

    requester_email = serializers.EmailField(
        source="requested_by.email",
        read_only=True,
    )

    reviewer_email = serializers.SerializerMethodField()

    class Meta:
        model = Refund

        fields = [
            "id",
            "payment",
            "payment_transaction_id",
            "brand_name",
            "brand_email",
            "requested_by",
            "requester_email",
            "amount",
            "reason",
            "status",
            "reviewed_by",
            "reviewer_email",
            "admin_note",
            "gateway_refund_id",
            "processed_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_brand_name(self, obj):
        payment = obj.payment

        if payment.subscription_id:
            return payment.subscription.brand.company_name

        if payment.gig_id:
            return payment.gig.brand.company_name

        return None

    def get_brand_email(self, obj):
        payment = obj.payment

        if payment.subscription_id:
            return payment.subscription.brand.user.email

        if payment.gig_id:
            return payment.gig.brand.user.email

        return None

    def get_reviewer_email(self, obj):
        if obj.reviewed_by_id:
            return obj.reviewed_by.email

        return None
