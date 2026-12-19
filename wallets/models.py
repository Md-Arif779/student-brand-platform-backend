from django.db import models

# Create your models here.

from django.db import models
from django.db.models import Q

from students.models import StudentProfile


class Wallet(models.Model):

    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="wallet",
    )

    available_balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
    )

    pending_balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
    )
    withdrawal_reserved_balance = models.DecimalField(
    max_digits=12,
    decimal_places=2,
    default=0.00,
)

    total_earned = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
    )

    total_withdrawn = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
    )

    currency = models.CharField(
        max_length=10,
        default="BDT",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(available_balance__gte=0),
                name="wallet_available_balance_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(pending_balance__gte=0),
                name="wallet_pending_balance_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(withdrawal_reserved_balance__gte=0),
                name="wallet_withdrawal_reserved_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(total_earned__gte=0),
                name="wallet_total_earned_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(total_withdrawn__gte=0),
                name="wallet_total_withdrawn_non_negative",
            ),
        ]

    def __str__(self):
        return f"Wallet - {self.student}"


class WalletTransaction(models.Model):

    TRANSACTION_TYPE_CHOICES = [
        ("CREDIT", "Credit"),
        ("DEBIT", "Debit"),
    ]

    SOURCE_CHOICES = [
        ("GIG_EARNING", "GIG Earning"),
        ("WITHDRAWAL", "Withdrawal"),
        ("REFUND", "Refund"),
        ("ADJUSTMENT", "Adjustment"),
    ]
    BALANCE_TYPE_CHOICES = [
    ("AVAILABLE", "Available Balance"),
    ("PENDING", "Pending Balance"),
    ("RESERVED", "Withdrawal Reserved Balance"),
]

    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name="transactions",
    )

    transaction_type = models.CharField(
        max_length=10,
        choices=TRANSACTION_TYPE_CHOICES,
    )

    source = models.CharField(
        max_length=20,
        choices=SOURCE_CHOICES,
    )
    balance_type = models.CharField(
        max_length=10,
        choices=BALANCE_TYPE_CHOICES,
        default="AVAILABLE",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    balance_after = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    reference = models.CharField(
        max_length=100,
        unique=True,
    )

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="wallet_transaction_amount_positive",
            ),
            models.CheckConstraint(
                condition=Q(balance_after__gte=0),
                name="wallet_transaction_balance_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.transaction_type} - {self.amount} {self.wallet.currency}"

class WithdrawalRequest(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("REJECTED", "Rejected"),
        ("FAILED", "Failed"),
    ]

    PAYMENT_METHOD_CHOICES = [
        ("BKASH", "bKash"),
        ("NAGAD", "Nagad"),
        ("BANK", "Bank Transfer"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="withdrawal_requests",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    currency = models.CharField(
        max_length=10,
        default="BDT",
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
    )

    account_reference = models.CharField(
        max_length=255,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )

    admin_note = models.TextField(
        blank=True,
    )

    transaction_reference = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    reviewed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_withdrawal_requests",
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
                condition=Q(amount__gt=0),
                name="withdrawal_request_amount_positive",
            ),
        ]

    def __str__(self):
        return (
            f"Withdrawal #{self.id} - "
            f"{self.student} - {self.amount}"
        )