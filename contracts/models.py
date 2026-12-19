from django.db import models

# Create your models here.
import uuid
from django.utils import timezone
from django.core.exceptions import ValidationError
from gigs.models import Gig, GigApplication
from brands.models import BrandProfile
from students.models import StudentProfile


class Contract(models.Model):

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("ACTIVE", "Active"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
        ("DISPUTED", "Disputed"),
    ]

    contract_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
    )

    gig = models.ForeignKey(
        Gig,
        on_delete=models.PROTECT,
        related_name="contracts",
    )

    application = models.OneToOneField(
        GigApplication,
        on_delete=models.PROTECT,
        related_name="contract",
    )

    brand = models.ForeignKey(
        BrandProfile,
        on_delete=models.PROTECT,
        related_name="contracts",
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="contracts",
    )

    title = models.CharField(max_length=255)

    description = models.TextField()

    compensation_amount = models.DecimalField(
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

    work_start_date = models.DateField()

    submission_deadline = models.DateField()

    deliverables_snapshot = models.JSONField(default=list)

    terms_and_conditions = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="ACTIVE",
    )

    activated_at = models.DateTimeField(
        default=timezone.now,
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)
    def clean(self):
        if not self.application_id:
            return

        if self.application.status != "HIRED":
            raise ValidationError({
                "application": "Contract can only be created for hired applications."
            })

        if self.gig_id != self.application.gig_id:
            raise ValidationError({
                "gig": "Contract GIG must match the application GIG."
            })

        if self.brand_id != self.gig.brand_id:
            raise ValidationError({
                "brand": "Contract brand must match the GIG brand."
            })

        if self.student_id != self.application.student_id:
            raise ValidationError({
                "student": "Contract student must match the hired applicant."
            })

        if self.compensation_amount <= 0:
            raise ValidationError({
                "compensation_amount": "Compensation must be greater than zero."
            })

        if self.submission_deadline < self.work_start_date:
            raise ValidationError({
                "submission_deadline": "Submission deadline cannot be before work start date."
            })
    def save(self, *args, **kwargs):
        if not self.contract_number:
            self.contract_number = (
                f"CTR-{uuid.uuid4().hex[:12].upper()}"
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return self.contract_number

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Contract"
        verbose_name_plural = "Contracts"
