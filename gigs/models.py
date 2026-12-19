from django.db import models

# Create your models here.

from django.conf import settings



class GigCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "GIG Category"
        verbose_name_plural = "GIG Categories"

    def __str__(self):
        return self.name


class Gig(models.Model):
    GIG_TYPE_CHOICES = [
        ("INDIVIDUAL", "Individual GIG"),
        ("MEMBERSHIP", "Membership GIG"),
    ]

    WORK_MODE_CHOICES = [
        ("REMOTE", "Remote"),
        ("ONSITE", "On-site"),
        ("HYBRID", "Hybrid"),
    ]

    COMPENSATION_TYPE_CHOICES = [
        ("PER_STUDENT", "Per Student"),
        ("TOTAL_BUDGET", "Total Budget"),
    ]

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("SUBMITTED", "Submitted"),
        ("UNDER_REVIEW", "Under Review"),
        ("APPROVED", "Approved"),
        ("PUBLISHED", "Published"),
        ("REJECTED", "Rejected"),
        ("CHANGES_REQUIRED", "Changes Required"),
        ("PAUSED", "Paused"),
        ("IN_PROGRESS", "In Progress"),
        ("COMPLETED", "Completed"),
        ("CLOSED", "Closed"),
    ]

    # Brand Information
    brand = models.ForeignKey(
        "brands.BrandProfile",
        on_delete=models.PROTECT,
        related_name="gigs",
    )
     # Membership Information
    subscription = models.ForeignKey(
        "packages.Subscription",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="gigs",
    )
    gig_type = models.CharField(
        max_length=20,
        choices=GIG_TYPE_CHOICES,
        default="INDIVIDUAL",
    )

    # Basic Information
    category = models.ForeignKey(
        GigCategory,
        on_delete=models.PROTECT,
        related_name="gigs",
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    requirements = models.TextField(blank=True)

    # Location
    work_mode = models.CharField(
        max_length=20,
        choices=WORK_MODE_CHOICES,
        default="REMOTE",
    )
    country = models.CharField(max_length=100, default="Bangladesh")
    city = models.CharField(max_length=100, blank=True)
    area = models.CharField(max_length=150, blank=True)

    # Schedule
    application_deadline = models.DateTimeField()
    work_start_date = models.DateField()
    submission_deadline = models.DateField()

    # Student Requirements
    required_students = models.PositiveIntegerField(default=1)
    applicant_limit = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    # Compensation
    compensation_type = models.CharField(
        max_length=20,
        choices=COMPENSATION_TYPE_CHOICES,
    )
    compensation_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )
    currency = models.CharField(max_length=3, default="BDT")
    payment_terms = models.TextField(blank=True)

    # Deliverables and Policies
    deliverables = models.TextField()
    revision_policy = models.TextField(blank=True)
    cancellation_rules = models.TextField(blank=True)

    # Moderation
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="DRAFT",
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_gigs",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    moderation_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "GIG"
        verbose_name_plural = "GIGs"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(required_students__gte=1),
                name="gig_required_students_min_1",
            ),
            models.CheckConstraint(
                condition=models.Q(compensation_amount__gt=0),
                name="gig_compensation_amount_positive",
            ),
        ]

    def __str__(self):
        return self.title


class GigDeliverable(models.Model):
    gig = models.ForeignKey(
        Gig,
        on_delete=models.CASCADE,
        related_name="deliverables_list",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=1)
    sort_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.gig.title} - {self.title}"


class GigModerationHistory(models.Model):

    ACTION_CHOICES = [
        ("SUBMITTED", "Submitted"),
        ("UNDER_REVIEW", "Under Review"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("CHANGES_REQUIRED", "Changes Required"),
        ("PUBLISHED", "Published"),
        ("PAUSED", "Paused"),
    ]

    gig = models.ForeignKey(
        Gig,
        on_delete=models.CASCADE,
        related_name="moderation_history",
    )
    action = models.CharField(
        max_length=30,
        choices=ACTION_CHOICES,
    )
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="gig_moderation_actions",
    )
    note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.gig.title} - {self.action}"



class GigApplication(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("SHORTLISTED", "Shortlisted"),
        ("ELIGIBILITY_COMPLETED", "Eligibility Completed"),
        ("HIRED", "Hired"),
        ("HIRING_REJECTED", "Hiring Rejected"),

        # Legacy statuses — backward compatibility
        ("ACCEPTED", "Accepted"),
        ("REJECTED", "Rejected"),

        ("WITHDRAWN", "Withdrawn"),
    ]

    gig = models.ForeignKey(
        Gig,
        on_delete=models.PROTECT,
        related_name="applications",
    )

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.PROTECT,
        related_name="gig_applications",
    )

    cover_letter = models.TextField()
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default="PENDING",
    )

    brand_note = models.TextField(blank=True)
    hiring_note = models.TextField(blank=True)
    hiring_reviewed_by = models.ForeignKey(
    "accounts.User",
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="reviewed_gig_hirings",
)

    hiring_reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_at"]
        verbose_name = "GIG Application"
        verbose_name_plural = "GIG Applications"

        constraints = [
            models.UniqueConstraint(
                fields=["gig", "student"],
                name="unique_student_gig_application",
            )
        ]

    def __str__(self):
        return (
            f"{self.student.full_name} - "
            f"{self.gig.title} - {self.status}"
        )