
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from contracts.services import ContractService
from commissions.services import CommissionService
from notifications.services import NotificationService
from .models import (
    Gig,
    GigCategory,
    GigDeliverable,
    GigModerationHistory,
    GigApplication,
)

from packages.models import Subscription
from packages.services import SubscriptionService


class GigCategoryService:

    @staticmethod
    def get_active_categories():
        return GigCategory.objects.filter(
            is_active=True
        ).order_by("name")

    @staticmethod
    def get_category_by_id(category_id):
        return GigCategory.objects.filter(
            id=category_id,
            is_active=True,
        ).first()


class GigService:

    @staticmethod
    def get_brand_gigs(brand):
        return Gig.objects.filter(
            brand=brand
        ).select_related(
            "category",
            "brand",
        )

    @staticmethod
    def get_gig_by_id(gig_id):
        return Gig.objects.filter(
            id=gig_id
        ).select_related(
            "brand",
            "category",
        ).first()

    @staticmethod
    def get_active_subscription(brand):
        subscription = SubscriptionService.get_active_subscription(
            brand
        )

        if not subscription:
            raise ValidationError(
                "An active subscription is required to create or publish GIGs."
            )

        return subscription

    
    @staticmethod
    def validate_gig_quota(subscription):

        if subscription.status != "ACTIVE":
            raise ValidationError(
                "An active subscription is required."
            )

        now = timezone.now()

        if (
            subscription.start_at is None
            or subscription.start_at > now
            or subscription.end_at is None
            or subscription.end_at <= now
        ):
            raise ValidationError(
                "Your subscription is not currently active."
            )

        if (
            subscription.gig_limit is not None
            and subscription.gigs_used >= subscription.gig_limit
        ):
            raise ValidationError(
                "Your GIG creation quota has been exhausted."
            )

    
    
    
    @staticmethod
    @transaction.atomic
    def create_gig(brand, validated_data):

        gig_type = validated_data.pop(
            "gig_type",
            "INDIVIDUAL",
        )

        subscription = None

        # Membership GIG validation
        if gig_type == "MEMBERSHIP":

            active_subscription = (
                GigService.get_active_subscription(brand)
            )

            subscription = (
                Subscription.objects
                .select_for_update()
                .filter(
                    id=active_subscription.id,
                    brand=brand,
                    status="ACTIVE",
                    start_at__lte=timezone.now(),
                    end_at__gt=timezone.now(),
                )
                .first()
            )

            if not subscription:
                raise ValidationError(
                    "Your active subscription has expired or is unavailable."
                )

            GigService.validate_gig_quota(subscription)

            # Reserve quota for unpaid draft Membership GIGs.
            reserved_gigs = Gig.objects.filter(
                subscription=subscription,
                gig_type="MEMBERSHIP",
                status="DRAFT",
            ).count()

            if (
                subscription.gig_limit is not None
                and subscription.gigs_used + reserved_gigs
                >= subscription.gig_limit
            ):
                raise ValidationError(
                    "Your GIG creation quota has been exhausted."
                )

        elif gig_type != "INDIVIDUAL":
            raise ValidationError(
                "Invalid GIG type."
            )

        # Extract structured deliverables.
        deliverables_data = validated_data.pop(
            "deliverables_list",
            [],
        )

        # Create GIG as DRAFT.
        gig = Gig.objects.create(
            brand=brand,
            gig_type=gig_type,
            subscription=subscription,
            **validated_data,
        )

        # Create structured deliverables.
        GigDeliverable.objects.bulk_create([
            GigDeliverable(
                gig=gig,
                **item,
            )
            for item in deliverables_data
        ])

        # IMPORTANT:
        # Do not increment subscription.gigs_used here.
        # Quota will be consumed after successful GIG funding.

        return gig


    @staticmethod
    @transaction.atomic
    def update_gig(gig, validated_data):

        gig = Gig.objects.select_for_update().get(
            id=gig.id
        )

        if gig.status not in ["DRAFT", "CHANGES_REQUIRED"]:
            raise ValidationError(
                "Only draft or changes-required GIGs can be updated."
            )

        # None means the field was not provided.
        deliverables_data = validated_data.pop(
            "deliverables_list",
            None,
        )

        for field, value in validated_data.items():
            setattr(gig, field, value)

        gig.save()

        # Replace existing deliverables only when provided.
        if deliverables_data is not None:
            gig.deliverables_list.all().delete()

            GigDeliverable.objects.bulk_create([
                GigDeliverable(
                    gig=gig,
                    **item,
                )
                for item in deliverables_data
            ])

        return gig


    
    @staticmethod
    @transaction.atomic
    def submit_for_review(gig, performed_by):

        gig = Gig.objects.select_for_update().get(
            id=gig.id
        )

        if gig.status not in ["DRAFT", "CHANGES_REQUIRED"]:
            raise ValidationError(
                "This GIG cannot be submitted for review."
            )

        GigService.get_active_subscription(gig.brand)

        if not gig.deliverables_list.exists():
            raise ValidationError(
                "At least one structured deliverable is required before submitting a GIG for review."
            )

        gig.status = "SUBMITTED"
        gig.save(update_fields=[
            "status",
            "updated_at",
        ])

        GigModerationHistory.objects.create(
            gig=gig,
            action="SUBMITTED",
            performed_by=performed_by,
        )

        return gig

    
    @staticmethod
    @transaction.atomic
    def start_review(gig, admin_user):

        gig = Gig.objects.select_for_update().get(id=gig.id)

        if gig.status != "SUBMITTED":
            raise ValidationError(
                "Only submitted GIGs can enter review."
            )

        gig.status = "UNDER_REVIEW"
        gig.reviewer = admin_user
        gig.reviewed_at = timezone.now()

        gig.save(update_fields=[
            "status",
            "reviewer",
            "reviewed_at",
            "updated_at",
        ])

        GigModerationHistory.objects.create(
            gig=gig,
            action="UNDER_REVIEW",
            performed_by=admin_user,
        )

        return gig


    
    @staticmethod
    @transaction.atomic
    def approve_gig(gig, admin_user, note=""):

        gig = Gig.objects.select_for_update().get(id=gig.id)

        if gig.status != "UNDER_REVIEW":
            raise ValidationError(
                "Only GIGs under review can be approved."
            )

        gig.status = "APPROVED"
        gig.reviewer = admin_user
        gig.reviewed_at = timezone.now()
        gig.moderation_note = note

        gig.save(update_fields=[
            "status",
            "reviewer",
            "reviewed_at",
            "moderation_note",
            "updated_at",
        ])

        GigModerationHistory.objects.create(
            gig=gig,
            action="APPROVED",
            performed_by=admin_user,
            note=note,
        )

        return gig


    
    @staticmethod
    @transaction.atomic
    def reject_gig(gig, admin_user, note):

        gig = Gig.objects.select_for_update().get(id=gig.id)

        if gig.status != "UNDER_REVIEW":
            raise ValidationError(
                "Only GIGs under review can be rejected."
            )

        if not note or not note.strip():
            raise ValidationError(
                "A rejection reason is required."
            )

        note = note.strip()

        gig.status = "REJECTED"
        gig.reviewer = admin_user
        gig.reviewed_at = timezone.now()
        gig.moderation_note = note

        gig.save(update_fields=[
            "status",
            "reviewer",
            "reviewed_at",
            "moderation_note",
            "updated_at",
        ])

        GigModerationHistory.objects.create(
            gig=gig,
            action="REJECTED",
            performed_by=admin_user,
            note=note,
        )

        return gig


    
    @staticmethod
    @transaction.atomic
    def request_changes(gig, admin_user, note):

        gig = Gig.objects.select_for_update().get(id=gig.id)

        if gig.status != "UNDER_REVIEW":
            raise ValidationError(
                "Only GIGs under review can require changes."
            )

        if not note or not note.strip():
            raise ValidationError(
                "A change request note is required."
            )

        note = note.strip()

        gig.status = "CHANGES_REQUIRED"
        gig.reviewer = admin_user
        gig.reviewed_at = timezone.now()
        gig.moderation_note = note

        gig.save(update_fields=[
            "status",
            "reviewer",
            "reviewed_at",
            "moderation_note",
            "updated_at",
        ])

        GigModerationHistory.objects.create(
            gig=gig,
            action="CHANGES_REQUIRED",
            performed_by=admin_user,
            note=note,
        )

        return gig

    
    @staticmethod
    @transaction.atomic
    def pause_gig(gig, admin_user, note=""):

        gig = Gig.objects.select_for_update().get(
            id=gig.id
        )

        if gig.status != "PUBLISHED":
            raise ValidationError(
                "Only published GIGs can be paused."
            )

        gig.status = "PAUSED"

        gig.save(update_fields=[
            "status",
            "updated_at",
        ])

        GigModerationHistory.objects.create(
            gig=gig,
            action="PAUSED",
            performed_by=admin_user,
            note=note,
        )

        return gig

    
    @staticmethod
    @transaction.atomic
    def publish_gig(gig, admin_user, note=""):

        gig = Gig.objects.select_for_update().get(
            id=gig.id
        )

        if gig.status != "APPROVED":
            raise ValidationError(
                "Only approved GIGs can be published."
            )

        active_subscription = GigService.get_active_subscription(
            gig.brand
        )

        subscription = Subscription.objects.select_for_update().filter(
            id=active_subscription.id,
            brand=gig.brand,
            status="ACTIVE",
            start_at__lte=timezone.now(),
            end_at__gt=timezone.now(),
        ).first()

        if not subscription:
            raise ValidationError(
                "An active subscription is required to publish this GIG."
            )

        gig.status = "PUBLISHED"
        gig.save(update_fields=[
            "status",
            "updated_at",
        ])

        GigModerationHistory.objects.create(
            gig=gig,
            action="PUBLISHED",
            performed_by=admin_user,
            note=note,
        )

        return gig



class GigApplicationService:

    @staticmethod
    @transaction.atomic
    def apply_for_gig(student, gig, cover_letter):

        gig = Gig.objects.select_for_update().filter(
            id=gig.id,
            status="PUBLISHED",
        ).first()

        if not gig:
            raise ValidationError(
                "This GIG is not available for applications."
            )

        # Require an active commission rate before application.
        commission_setting = CommissionService.get_active_rate(gig)
        # Verify student university verification.
        verification = getattr(
            student,
            "verification",
            None,
        )

        if not verification or verification.status != "APPROVED":
            raise ValidationError(
                "Your university verification must be approved before applying."
            )

        # Check application deadline.
        if gig.application_deadline <= timezone.now():
            raise ValidationError(
                "The application deadline has passed."
            )

        # Check applicant limit.
        current_applications = gig.applications.filter(
            status__in=[
                "PENDING",
                "SHORTLISTED",
                "ELIGIBILITY_COMPLETED",
                "HIRED",
                "ACCEPTED",
            ]
        ).count()

        if (
            gig.applicant_limit is not None
            and current_applications >= gig.applicant_limit
        ):
            raise ValidationError(
                "This GIG has reached its applicant limit."
            )

        # Prevent duplicate application.
        if GigApplication.objects.filter(
            gig=gig,
            student=student,
        ).exists():
            raise ValidationError(
                "You have already applied for this GIG."
            )

        application = GigApplication.objects.create(
            gig=gig,
            student=student,
            cover_letter=cover_letter,
            commission_rate=commission_setting.rate,
        )

        NotificationService.create_notification(
            recipient=gig.brand.user,
            notification_type="APPLICATION",
            title="New GIG Application",
            message=f"A student has applied for your GIG: {gig.title}.",
            related_object_type="GIG_APPLICATION",
            related_object_id=application.id,
        )

        return application

    @staticmethod
    def get_student_applications(student):
        return GigApplication.objects.filter(
            student=student
        ).select_related(
            "gig",
            
            "gig__brand",
            "gig__category",
        )

    @staticmethod
    def get_application_by_id(application_id):
        return GigApplication.objects.filter(
            id=application_id
        ).select_related(
            "gig",
            "student",
            "student__user",
        ).first()

    @staticmethod
    @transaction.atomic
    def shortlist_application(application_id, brand):

        application = (
            GigApplication.objects
            .select_for_update()
            .filter(
                id=application_id,
                gig__brand=brand,
            )
            .first()
        )

        if not application:
            raise ValidationError(
                "Application not found for this brand."
            )

        if application.status != "PENDING":
            raise ValidationError(
                "Only pending applications can be shortlisted."
            )

        application.status = "SHORTLISTED"
        application.save(
            update_fields=["status", "updated_at"]
        )

        NotificationService.create_notification(
            recipient=application.student.user,
            notification_type="SHORTLIST",
            title="You Have Been Shortlisted",
            message=f"You have been shortlisted for the GIG: {application.gig.title}.",
            related_object_type="GIG_APPLICATION",
            related_object_id=application.id,
        )

        return application

    @staticmethod
    @transaction.atomic
    def complete_eligibility(application_id, brand, brand_note=""):

        application = (
            GigApplication.objects
            .select_for_update()
            .filter(
                id=application_id,
                gig__brand=brand,
            )
            .first()
        )

        if not application:
            raise ValidationError(
                "Application not found for this brand."
            )

        if application.status != "SHORTLISTED":
            raise ValidationError(
                "Only shortlisted applications can complete eligibility."
            )

        application.status = "ELIGIBILITY_COMPLETED"
        application.brand_note = brand_note

        application.save(
            update_fields=[
                "status",
                "brand_note",
                "updated_at",
            ]
        )

        return application



class AdminGigHiringService:
    @staticmethod
    @transaction.atomic
    def process_hiring_decision(application_id, admin_user, decision, note=""):
        application = (
            GigApplication.objects.select_for_update()
            .filter(id=application_id)
            .first()
        )

        if not application:
            raise ValidationError("Application not found.")

        if application.status != "ELIGIBILITY_COMPLETED":
            raise ValidationError(
                "Only eligibility-completed applications can be hired or rejected."
            )

        if decision not in ["HIRE", "REJECT"]:
            raise ValidationError("Invalid hiring decision. Use HIRE or REJECT.")

        if decision == "REJECT" and not note.strip():
            raise ValidationError("A rejection note is required.")

        if decision == "HIRE":
            application.status = "HIRED"
        else:
            application.status = "HIRING_REJECTED"

        application.hiring_reviewed_by = admin_user
        application.hiring_reviewed_at = timezone.now()

        # Preserve Brand's eligibility note.
        # Store Admin's decision note separately.
        application.hiring_note = note

        application.save(
            update_fields=[
                "status",
                "hiring_reviewed_by",
                "hiring_reviewed_at",
                "hiring_note",
                "updated_at",
            ]
        )
        if decision == "HIRE":
            # Create a contract for the hired application.
            ContractService.create_contract_for_application(application)

            NotificationService.create_notification(
                recipient=application.student.user,
                notification_type="HIRE",
                title="Congratulations! You Have Been Hired",
                message=f"You have been hired for the GIG: {application.gig.title}.",
                related_object_type="GIG_APPLICATION",
                related_object_id=application.id,
            )

        else:
            NotificationService.create_notification(
                recipient=application.student.user,
                notification_type="REJECTION",
                title="GIG Hiring Decision",
                message=f"Your application for the GIG '{application.gig.title}' was not selected. Note: {note}",
                related_object_type="GIG_APPLICATION",
                related_object_id=application.id,
            )

        return application


class AdminGigDeliverablesService:

    @staticmethod
    def replace_deliverables(gig, deliverables_data):

        with transaction.atomic():

            locked_gig = Gig.objects.select_for_update().get(
                pk=gig.pk
            )

            if locked_gig.status not in ["PUBLISHED", "PAUSED"]:
                raise ValidationError(
                    "Deliverables can only be updated for published or paused GIGs."
                )

            # Do not modify deliverables after contract creation.
            if locked_gig.contracts.exists():
                raise ValidationError(
                    "Deliverables cannot be changed because contracts already exist for this GIG."
                )

            if not deliverables_data:
                raise ValidationError(
                    "At least one deliverable is required."
                )

            # Remove existing structured deliverables.
            locked_gig.deliverables_list.all().delete()

            # Create new structured deliverables.
            GigDeliverable.objects.bulk_create([
                GigDeliverable(
                    gig=locked_gig,
                    **item
                )
                for item in deliverables_data
            ])

            return locked_gig
