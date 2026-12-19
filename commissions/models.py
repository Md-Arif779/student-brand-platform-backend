
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q

from gigs.models import Gig


class CommissionSetting(models.Model):

    gig = models.ForeignKey(
        Gig,
        on_delete=models.PROTECT,
        related_name="commission_settings",
    )

    rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_commission_settings",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["gig"],
                condition=Q(is_active=True),
                name="unique_active_gig_commission",
            ),
            models.CheckConstraint(
                condition=Q(rate__gte=0) & Q(rate__lte=100),
                name="commission_rate_between_0_and_100",
            ),
        ]

    def __str__(self):
        return f"GIG #{self.gig_id} - {self.rate}%"
