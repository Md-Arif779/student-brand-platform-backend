
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Notification


class NotificationService:

    @staticmethod
    @transaction.atomic
    def create_notification(
        recipient,
        notification_type,
        title,
        message,
        related_object_type="",
        related_object_id=None,
    ):
        if not recipient or not recipient.is_authenticated:
            raise ValidationError("A valid recipient is required.")

        if notification_type not in dict(Notification.TYPE_CHOICES):
            raise ValidationError("Invalid notification type.")

        if not isinstance(title, str) or not title.strip():
            raise ValidationError("Notification title is required.")

        if len(title.strip()) > 200:
            raise ValidationError("Notification title cannot exceed 200 characters.")

        if not isinstance(message, str) or not message.strip():
            raise ValidationError("Notification message is required.")

        if not isinstance(related_object_type, str):
            raise ValidationError("Related object type must be text.")

        if len(related_object_type) > 50:
            raise ValidationError(
                "Related object type cannot exceed 50 characters."
            )

        if related_object_id is not None and (
            not isinstance(related_object_id, int)
            or isinstance(related_object_id, bool)
            or related_object_id <= 0
        ):
            raise ValidationError("Invalid related object ID.")

        return Notification.objects.create(
            recipient=recipient,
            notification_type=notification_type,
            title=title.strip(),
            message=message.strip(),
            related_object_type=related_object_type.strip(),
            related_object_id=related_object_id,
        )

    @staticmethod
    @transaction.atomic
    def mark_as_read(notification_id, user):
        try:
            notification = (
                Notification.objects
                .select_for_update()
                .get(id=notification_id, recipient=user)
            )
        except Notification.DoesNotExist:
            raise ValidationError("Notification not found.")

        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(
                update_fields=["is_read", "read_at"]
            )

        return notification

    @staticmethod
    @transaction.atomic
    def mark_all_as_read(user):
        now = timezone.now()

        return Notification.objects.filter(
            recipient=user,
            is_read=False,
        ).update(
            is_read=True,
            read_at=now,
        )
