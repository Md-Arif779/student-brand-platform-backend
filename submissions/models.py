from django.db import models

# Create your models here.

from django.conf import settings

class WorkSubmission(models.Model):

    STATUS_CHOICES = [
        ("SUBMITTED", "Submitted"),
        ("REVISION_REQUESTED", "Revision Requested"),
        ("APPROVED", "Approved"),
    ]

    contract = models.ForeignKey(
        "contracts.Contract",
        on_delete=models.PROTECT,
        related_name="submissions",
    )

    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="work_submissions",
    )

    version_number = models.PositiveIntegerField(default=1)

    description = models.TextField()

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="SUBMITTED",
    )

    review_note = models.TextField(blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reviewed_submissions",
        null=True,
        blank=True,
    )

    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["contract", "version_number"],
                name="unique_contract_submission_version",
            )
        ]

    def __str__(self):
        return (
            f"{self.contract.contract_number} "
            f"- Version {self.version_number}"
        )


class SubmissionAttachment(models.Model):

    submission = models.ForeignKey(
        WorkSubmission,
        on_delete=models.CASCADE,
        related_name="attachments",
    )

    file = models.FileField(
        upload_to="submissions/attachments/"
    )

    file_name = models.CharField(max_length=255, blank=True)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file_name or self.file.name
