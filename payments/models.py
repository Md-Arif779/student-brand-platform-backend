import uuid
from django.conf import settings
from django.db import models
from django.db.models import Q


def generate_transaction_id():
    return f"SBP-{uuid.uuid4().hex[:24].upper()}"


class Payment(models.Model):

    PAYMENT_TYPE_CHOICES = [
        ("MEMBERSHIP", "Membership Payment"),
        ("GIG_FUNDING", "GIG Funding"),
    ]

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("SUCCESS", "Success"),
        ("FAILED", "Failed"),
        ("CANCELLED", "Cancelled"),
        ("REFUNDED", "Refunded"),
    ]

    GATEWAY_CHOICES = [
        ("SSLCOMMERZ", "SSLCommerz"),
    ]

    payment_type = models.CharField(
        max_length=20,
        choices=PAYMENT_TYPE_CHOICES,
    )

    gateway = models.CharField(
        max_length=20,
        choices=GATEWAY_CHOICES,
        default="SSLCOMMERZ",
    )

    # Membership payment অথবা GIG funding
    subscription = models.ForeignKey(
        "packages.Subscription",
        on_delete=models.PROTECT,
        related_name="payments",
        null=True,
        blank=True,
    )

    gig = models.ForeignKey(
        "gigs.Gig",
        on_delete=models.PROTECT,
        related_name="payments",
        null=True,
        blank=True,
    )

    # Merchant-generated unique transaction ID
    tran_id = models.CharField(
        max_length=64,
        unique=True,
        default=generate_transaction_id,
        editable=False,
    )
    session_key = models.CharField(
        max_length=100,
        blank=True,
    )

    gateway_page_url = models.URLField(
        max_length=500,
        blank=True,
    )
    session_expires_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    gateway_transaction_id = models.CharField(
    max_length=100,
    blank=True,
    null=True,
        unique=True,
    )

    validation_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        unique=True,
    )

    bank_transaction_id = models.CharField(
        max_length=100,
        blank=True,
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    currency = models.CharField(
        max_length=3,
        default="BDT",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )

    gateway_response = models.JSONField(
        default=dict,
        blank=True,
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        payment_type="MEMBERSHIP",
                        subscription__isnull=False,
                        gig__isnull=True,
                    )
                    |
                    Q(
                        payment_type="GIG_FUNDING",
                        subscription__isnull=True,
                        gig__isnull=False,
                    )
                ),
                name="valid_payment_target",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="payment_amount_positive",
            ),
        ]

    def __str__(self):
        return f"{self.tran_id} - {self.payment_type} - {self.status}"


class Refund(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="refunds",
    )

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="refund_requests",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_refunds",
    )

    admin_note = models.TextField(
        blank=True,
    )

    gateway_refund_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )

    gateway_response = models.JSONField(
        default=dict,
        blank=True,
    )

    processed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="refund_amount_positive",
            ),
        ]

    def __str__(self):
        return (
            f"Refund #{self.id} - "
            f"{self.payment.tran_id} - "
            f"{self.status}"
        )
