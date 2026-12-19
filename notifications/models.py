from django.db import models

# Create your models here.

from django.conf import settings
from django.db import models
from django.db.models import Q


class Notification(models.Model):

    TYPE_CHOICES = [
        ("APPLICATION", "Application"),
        ("SHORTLIST", "Shortlisted"),
        ("REJECTION", "Rejected"),
        ("HIRE", "Hired"),
        ("CONTRACT", "Contract"),
        ("SUBMISSION", "Submission"),
        ("REVISION", "Revision Requested"),
        ("APPROVAL", "Submission Approved"),
        ("COMPLETION", "Contract Completed"),
        ("PAYMENT", "Payment"),
        ("PAYOUT", "Payout"),
        ("SYSTEM", "System"),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )

    notification_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default="SYSTEM",
    )

    title = models.CharField(max_length=200)
    message = models.TextField()

    related_object_type = models.CharField(
        max_length=50,
        blank=True,
    )

    related_object_id = models.PositiveBigIntegerField(
        null=True,
        blank=True,
    )

    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["recipient", "is_read", "-created_at"],
                name="notif_recipient_read_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(is_read=False, read_at__isnull=True)
                    | Q(is_read=True, read_at__isnull=False)
                ),
                name="notification_read_at_consistent",
            ),
        ]

    def __str__(self):
        return f"{self.title} - {self.recipient}"
