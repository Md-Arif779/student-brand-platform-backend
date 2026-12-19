import calendar
from django.db import models, transaction
from django.utils import timezone
from .models import Package, Subscription, SubscriptionQuotaAdjustment
from django.core.exceptions import ValidationError

class PackageService:

    @staticmethod
    def get_active_packages():
        return Package.objects.filter(is_active=True).order_by("price")
    @staticmethod
    def get_all_packages():
        return Package.objects.all().order_by("price", "name")

    @staticmethod
    def get_package_by_id(package_id):
        return Package.objects.filter(
            id=package_id,
            is_active=True,
        ).first()

    @staticmethod
    def get_package_for_admin(package_id):
        return Package.objects.filter(id=package_id).first()

    @staticmethod
    @transaction.atomic
    def create_package(validated_data):
        return Package.objects.create(**validated_data)

    @staticmethod
    @transaction.atomic
    def update_package(package, validated_data):
        for field, value in validated_data.items():
            setattr(package, field, value)

        package.save()
        return package
    def add_months(value, months):
        month_index = value.month - 1 + months

        year = value.year + month_index // 12
        month = month_index % 12 + 1

        day = min(
            value.day,
            calendar.monthrange(year, month)[1],
        )

        return value.replace(
            year=year,
            month=month,
            day=day,
        )



class SubscriptionService:

    @staticmethod
    def get_brand_subscriptions(brand):
        return Subscription.objects.filter(
            brand=brand
        ).select_related("package").order_by("-created_at")

    @staticmethod
    def get_active_subscription(brand):
        now = timezone.now()

        return Subscription.objects.filter(
            brand=brand,
            status="ACTIVE",
            start_at__lte=now,
            end_at__gt=now,
        ).select_related("package").first()

    @staticmethod
    @transaction.atomic
    def create_subscription(brand, package):
        return Subscription.objects.create(
            brand=brand,
            package=package,
            status="PENDING",
            gig_limit=package.gig_limit,
            applicant_limit=package.applicant_limit,
            student_selection_limit=package.student_selection_limit,
            campaign_limit=package.campaign_limit,
            storage_limit_mb=package.storage_limit_mb,
        )
    @staticmethod
    def has_pending_or_active_subscription(brand):
        now = timezone.now()

        return Subscription.objects.filter(
            brand=brand,
            status__in=["PENDING", "ACTIVE"],
        ).filter(
            models.Q(status="PENDING")
            | models.Q(
                status="ACTIVE",
                start_at__lte=now,
                end_at__gt=now,
            )
        ).exists()

    @staticmethod
    @transaction.atomic
    def expire_subscriptions():
        now = timezone.now()

        expired_subscriptions = Subscription.objects.filter(
            status="ACTIVE",
            end_at__lte=now,
        )

        count = expired_subscriptions.update(
            status="EXPIRED",
            updated_at=now,
        )

        return count

    @staticmethod
    @transaction.atomic
    def activate_subscription(subscription):
        raise ValidationError(
            "Subscriptions can only be activated after verified payment."
        )

    
    @staticmethod
    @transaction.atomic
    def activate_after_verified_payment(subscription):
        subscription = (
            Subscription.objects
            .select_for_update()
            .select_related("package")
            .get(id=subscription.id)
        )

        if subscription.status != "PENDING":
            raise ValidationError(
                "Only pending subscriptions can be activated."
            )

        now = timezone.now()

        if subscription.package.billing_cycle == "MONTHLY":
            months = 1
        elif subscription.package.billing_cycle == "QUARTERLY":
            months = 3
        elif subscription.package.billing_cycle == "YEARLY":
            months = 12
        else:
            raise ValidationError(
                "Invalid package billing cycle."
            )

        subscription.status = "ACTIVE"
        subscription.start_at = now
        subscription.end_at = PackageService.add_months(
            now,
            months,
        )

        subscription.save(
            update_fields=[
                "status",
                "start_at",
                "end_at",
                "updated_at",
            ]
        )

        return subscription



class SubscriptionQuotaAdjustmentService:

    QUOTA_FIELD_MAP = {
        "GIG": "gig_limit",
        "APPLICANT": "applicant_limit",
        "STUDENT_SELECTION": "student_selection_limit",
        "CAMPAIGN": "campaign_limit",
        "STORAGE": "storage_limit_mb",
    }

    @staticmethod
    @transaction.atomic
    def create_adjustment(
        subscription,
        quota_type,
        amount,
        reason,
        adjusted_by=None,
    ):
        field_name = (
            SubscriptionQuotaAdjustmentService.QUOTA_FIELD_MAP.get(
                quota_type
            )
        )

        if not field_name:
            raise ValidationError("Invalid quota type.")

        if amount == 0:
            raise ValidationError("Adjustment amount cannot be zero.")

        current_limit = getattr(subscription, field_name)

        if current_limit is None:
            raise ValidationError(
                "This quota is unlimited. No adjustment is required."
            )

        new_limit = current_limit + amount

        if new_limit < 0:
            raise ValidationError(
                "Adjustment cannot make the quota negative."
            )

        setattr(subscription, field_name, new_limit)
        subscription.save(update_fields=[field_name, "updated_at"])

        adjustment = SubscriptionQuotaAdjustment.objects.create(
            subscription=subscription,
            quota_type=quota_type,
            amount=amount,
            reason=reason,
            adjusted_by=adjusted_by,
        )

        return adjustment
