from django.db import models

# Create your models here.

from django.conf import settings
from django.db import models
from django.db.models import Q

from contracts.models import Contract


class Payout(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
        ("REJECTED", "Rejected"),
    ]

    PAYMENT_METHOD_CHOICES = [
        ("BKASH", "bKash"),
        ("NAGAD", "Nagad"),
        ("BANK", "Bank Transfer"),
        ("OTHER", "Other"),
    ]

    contract = models.OneToOneField(
        Contract,
        on_delete=models.PROTECT,
        related_name="payout",
    )

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.PROTECT,
        related_name="payouts",
    )

    gross_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    commission_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    net_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    currency = models.CharField(
        max_length=10,
        default="BDT",
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        blank=True,
    )

    account_reference = models.CharField(
        max_length=255,
        blank=True,
    )

    transaction_reference = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )

    admin_note = models.TextField(blank=True)

    requested_at = models.DateTimeField(auto_now_add=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_payouts",
    )

    reviewed_at = models.DateTimeField(
        null=True,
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

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(gross_amount__gt=0),
                name="payout_gross_amount_positive",
            ),
            models.CheckConstraint(
                condition=Q(commission_amount__isnull=True) | Q(commission_amount__gte=0),
                name="payout_commission_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(net_amount__isnull=True) | Q(net_amount__gte=0),
                name="payout_net_amount_non_negative",
            ),
        ]

    def __str__(self):
        return f"Payout #{self.id} - {self.contract.contract_number}"
