from django.db import transaction
from django.utils import timezone

from .models import StudentProfile, StudentVerification


class StudentProfileService:

    @staticmethod
    @transaction.atomic
    def create_profile(
        user,
        full_name,
        profile_photo=None,
        date_of_birth=None,
        gender="",
        bio="",
        location="",
        skills=None,
    ):
        profile = StudentProfile.objects.create(
            user=user,
            full_name=full_name,
            profile_photo=profile_photo,
            date_of_birth=date_of_birth,
            gender=gender,
            bio=bio,
            location=location,
            skills=skills or [],
        )

        return profile

    @staticmethod
    @transaction.atomic
    def update_profile(
        profile,
        full_name,
        profile_photo=None,
        date_of_birth=None,
        gender="",
        bio="",
        location="",
        skills=None,
    ):
        profile.full_name = full_name
        profile.date_of_birth = date_of_birth
        profile.gender = gender
        profile.bio = bio
        profile.location = location
        profile.skills = skills or []

        if profile_photo is not None:
            profile.profile_photo = profile_photo

        profile.save()

        return profile

    @staticmethod
    def get_profile(user):
        return StudentProfile.objects.filter(
            user=user
        ).first()


class StudentVerificationService:

    @staticmethod
    @transaction.atomic
    def submit_verification(
        student_profile,
        university,
        department,
        university_student_id,
        graduation_year,
        method,
        university_email="",
        document=None,
    ):
        verification = StudentVerification.objects.filter(
            student=student_profile
        ).first()

        if verification and verification.status in {
            StudentVerification.Status.PENDING,
            StudentVerification.Status.UNDER_REVIEW,
            StudentVerification.Status.APPROVED,
        }:
            raise ValueError(
                "A verification request is already pending, under review, or approved."
            )

        if verification is None:
            verification = StudentVerification(
                student=student_profile,
            )

        verification.university = university
        verification.department = department
        verification.university_student_id = university_student_id
        verification.graduation_year = graduation_year
        verification.method = method
        verification.university_email = university_email or ""

        if document is not None:
            verification.document = document

        verification.status = StudentVerification.Status.PENDING
        verification.rejection_reason = ""
        verification.reviewed_by = None
        verification.reviewed_at = None
        verification.submitted_at = timezone.now()

        verification.save()

        return verification

    @staticmethod
    def get_verification(student_profile):
        return StudentVerification.objects.filter(
            student=student_profile
        ).select_related(
            "university",
        ).first()
