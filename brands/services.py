from django.utils import timezone
from .models import BrandProfile


class BrandProfileService:

    @staticmethod
    def get_profile(user):
        return BrandProfile.objects.filter(user=user).first()

    @staticmethod
    def create_profile(user, validated_data):
        if BrandProfile.objects.filter(user=user).exists():
            raise ValueError("Brand profile already exists.")

        return BrandProfile.objects.create(
            user=user,
            **validated_data,
        )

    @staticmethod
    def update_profile(profile, validated_data):
        for field, value in validated_data.items():
            setattr(profile, field, value)

        profile.save()
        return profile

    


# Add these methods inside the existing BrandProfileService class.

    @staticmethod
    def submit_verification(profile):
        allowed_statuses = {
            BrandProfile.VerificationStatus.NOT_SUBMITTED,
            BrandProfile.VerificationStatus.REJECTED,
            BrandProfile.VerificationStatus.RESUBMIT_REQUIRED,
        }

        if profile.verification_status not in allowed_statuses:
            raise ValueError(
                "Verification cannot be submitted in the current status."
            )

        profile.verification_status = (
            BrandProfile.VerificationStatus.PENDING
        )
        profile.rejection_reason = ""
        profile.reviewed_by = None
        profile.reviewed_at = None
        profile.submitted_at = timezone.now()

        profile.save(
            update_fields=[
                "verification_status",
                "rejection_reason",
                "reviewed_by",
                "reviewed_at",
                "submitted_at",
                "updated_at",
            ]
        )

        return profile


    
    @staticmethod
    def review_verification(profile, reviewer, decision, rejection_reason=""):
        allowed_decisions = {
            BrandProfile.VerificationStatus.APPROVED,
            BrandProfile.VerificationStatus.REJECTED,
            BrandProfile.VerificationStatus.RESUBMIT_REQUIRED,
        }

        if decision not in allowed_decisions:
            raise ValueError("Invalid verification decision.")

        if profile.verification_status not in {
            BrandProfile.VerificationStatus.PENDING,
            BrandProfile.VerificationStatus.UNDER_REVIEW,
        }:
            raise ValueError(
                "Only pending or under-review requests can be reviewed."
            )

        if decision in {
            BrandProfile.VerificationStatus.REJECTED,
            BrandProfile.VerificationStatus.RESUBMIT_REQUIRED,
        } and not rejection_reason.strip():
            raise ValueError(
                "A reason is required for rejection or resubmission."
            )

        profile.verification_status = decision
        profile.rejection_reason = (
            rejection_reason.strip()
            if decision in {
                BrandProfile.VerificationStatus.REJECTED,
                BrandProfile.VerificationStatus.RESUBMIT_REQUIRED,
            }
            else ""
        )
        profile.reviewed_by = reviewer
        profile.reviewed_at = timezone.now()

        profile.save(
            update_fields=[
                "verification_status",
                "rejection_reason",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )

        return profile


