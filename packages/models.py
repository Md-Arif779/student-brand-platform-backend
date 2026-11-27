from django.db import models

# Create your models here.

from django.conf import settings

from django.db import models


class Package(models.Model):

    BILLING_CYCLE_CHOICES = [
        ("MONTHLY", "Monthly"),
        ("QUARTERLY", "Quarterly"),
        ("YEARLY", "Yearly"),
    ]

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )

    billing_cycle = models.CharField(
        max_length=20,
        choices=BILLING_CYCLE_CHOICES,
    )

    gig_limit = models.PositiveIntegerField(default=0)
    applicant_limit = models.PositiveIntegerField(null=True, blank=True)
    student_selection_limit = models.PositiveIntegerField(null=True, blank=True)
    campaign_limit = models.PositiveIntegerField(null=True, blank=True)

    # Storage limit will be stored in MB.
    storage_limit_mb = models.PositiveIntegerField(default=0)

    feature_flags = models.JSONField(default=dict, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["price", "name"]

    def __str__(self):
        return self.name


class Subscription(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("ACTIVE", "Active"),
        ("EXPIRED", "Expired"),
        ("CANCELLED", "Cancelled"),
    ]

    brand = models.ForeignKey(
        "brands.BrandProfile",
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )

    package = models.ForeignKey(
        Package,
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )

    # Subscription period
    start_at = models.DateTimeField(null=True, blank=True)
    end_at = models.DateTimeField(null=True, blank=True)

    # Quota snapshots: preserve purchased package limits
    gig_limit = models.PositiveIntegerField(default=0)
    applicant_limit = models.PositiveIntegerField(null=True, blank=True)
    student_selection_limit = models.PositiveIntegerField(null=True, blank=True)
    campaign_limit = models.PositiveIntegerField(null=True, blank=True)
    storage_limit_mb = models.PositiveIntegerField(default=0)

    # Usage tracking
    gigs_used = models.PositiveIntegerField(default=0)
    applicants_used = models.PositiveIntegerField(default=0)
    students_selected = models.PositiveIntegerField(default=0)
    campaigns_used = models.PositiveIntegerField(default=0)
    storage_used_mb = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.brand.company_name} - {self.package.name}"


class SubscriptionQuotaAdjustment(models.Model):

    QUOTA_TYPE_CHOICES = [
        ("GIG", "Gig"),
        ("APPLICANT", "Applicant"),
        ("STUDENT_SELECTION", "Student Selection"),
        ("CAMPAIGN", "Campaign"),
        ("STORAGE", "Storage"),
    ]

    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="quota_adjustments",
    )

    quota_type = models.CharField(
        max_length=30,
        choices=QUOTA_TYPE_CHOICES,
    )

    # Positive value adds quota; negative value removes quota.
    amount = models.IntegerField()

    reason = models.TextField()

    adjusted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subscription_quota_adjustments",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.subscription.brand.company_name} - "
            f"{self.quota_type} ({self.amount:+})"
        )
