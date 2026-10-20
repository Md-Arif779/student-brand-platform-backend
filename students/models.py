
from django.conf import settings
from django.db import models


class University(models.Model):
    name = models.CharField(
        max_length=200,
        unique=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Universities"

    def __str__(self):
        return self.name


class StudentProfile(models.Model):

    class Gender(models.TextChoices):
        MALE = "MALE", "Male"
        FEMALE = "FEMALE", "Female"
        OTHER = "OTHER", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )

    full_name = models.CharField(
        max_length=150,
    )

    profile_photo = models.ImageField(
        upload_to="students/profile/",
        blank=True,
        null=True,
    )

    date_of_birth = models.DateField(
        blank=True,
        null=True,
    )

    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        blank=True,
    )

    bio = models.TextField(
        blank=True,
    )

    location = models.CharField(
        max_length=150,
        blank=True,
    )

    skills = models.JSONField(
        default=list,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    def __str__(self):
        return self.full_name


class StudentVerification(models.Model):

    class Method(models.TextChoices):
        UNIVERSITY_EMAIL = (
            "UNIVERSITY_EMAIL",
            "University Email",
        )
        STUDENT_ID = (
            "STUDENT_ID",
            "Student ID",
        )
        ENROLLMENT_DOCUMENT = (
            "ENROLLMENT_DOCUMENT",
            "Enrollment Document",
        )

    class Status(models.TextChoices):
        NOT_SUBMITTED = (
            "NOT_SUBMITTED",
            "Not Submitted",
        )
        PENDING = "PENDING", "Pending"
        UNDER_REVIEW = (
            "UNDER_REVIEW",
            "Under Review",
        )
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        RESUBMIT_REQUIRED = (
            "RESUBMIT_REQUIRED",
            "Resubmission Required",
        )

    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="verification",
    )

    university = models.ForeignKey(
        University,
        on_delete=models.PROTECT,
        related_name="student_verifications",
    )

    department = models.CharField(
        max_length=150,
    )

    university_student_id = models.CharField(max_length=100)

    graduation_year = models.PositiveSmallIntegerField()

    method = models.CharField(
        max_length=30,
        choices=Method.choices,
    )

    university_email = models.EmailField(
        blank=True,
    )

    document = models.FileField(
        upload_to="students/verification/",
        blank=True,
        null=True,
    )

    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.NOT_SUBMITTED,
    )

    rejection_reason = models.TextField(
        blank=True,
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_student_verifications",
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    reviewed_at = models.DateTimeField(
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

    def __str__(self):
        return (
            f"{self.student.full_name} - "
            f"{self.university.name} - "
            f"{self.status}"
        )
