from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from .models import (
    StudentProfile,
    StudentVerification,
    StudentEducation,
    StudentSocialProfile,
    PortfolioItem,
    ProfileMedia,
)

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


class StudentEducationService:

    @staticmethod
    def get_educations(student):
        return StudentEducation.objects.filter(
            student=student
        ).select_related(
            "university",
            "department"
        )

    @staticmethod
    def get_education(student, education_id):
        return StudentEducation.objects.filter(
            student=student,
            id=education_id
        ).select_related(
            "university",
            "department"
        ).first()

    @staticmethod
    @transaction.atomic
    def create_education(student, validated_data):
        is_current = validated_data.get("is_current", False)

        if is_current:
            existing_current = StudentEducation.objects.filter(
                student=student,
                is_current=True
            ).exists()

            if existing_current:
                raise ValidationError(
                    "You already have a current education. "
                    "Update your existing current education first."
                )

        return StudentEducation.objects.create(
            student=student,
            **validated_data
        )

    @staticmethod
    @transaction.atomic
    def update_education(student, education_id, validated_data):
        education = StudentEducationService.get_education(
            student,
            education_id
        )

        if not education:
            raise ValidationError("Education record not found.")

        is_current = validated_data.get(
            "is_current",
            education.is_current
        )

        if is_current:
            another_current = StudentEducation.objects.filter(
                student=student,
                is_current=True
            ).exclude(
                id=education.id
            ).exists()

            if another_current:
                raise ValidationError(
                    "Another current education already exists."
                )

        for field, value in validated_data.items():
            setattr(education, field, value)

        education.save()

        return education

    @staticmethod
    @transaction.atomic
    def delete_education(student, education_id):
        education = StudentEducationService.get_education(
            student,
            education_id
        )

        if not education:
            raise ValidationError("Education record not found.")

        education.delete()
        return True


# ==========================================
# STUDENT SKILLS & INTERESTS SERVICE
# ==========================================

class StudentSkillsInterestsService:

    @staticmethod
    def get_skills_interests(student):
        return student

    @staticmethod
    def update_skills_interests(student, validated_data):

        skills = validated_data.get("skills")

        if skills is not None:
            student.skills = skills
            student.save(update_fields=["skills", "updated_at"])

        interests = validated_data.get("interests")

        if interests is not None:
            student.interests.set(interests)

        return student

# ==========================================
# STUDENT PORTFOLIO SERVICE
# ==========================================


class StudentPortfolioService:

    @staticmethod
    def get_portfolio_items(student):
        return PortfolioItem.objects.filter(
            student=student
        )

    @staticmethod
    def get_portfolio_item(student, item_id):
        return PortfolioItem.objects.filter(
            student=student,
            id=item_id
        ).first()

    @staticmethod
    def create_portfolio_item(student, validated_data):
        return PortfolioItem.objects.create(
            student=student,
            **validated_data
        )

    @staticmethod
    def update_portfolio_item(item, validated_data):
        for field, value in validated_data.items():
            setattr(item, field, value)

        item.save()

        return item

    @staticmethod
    def delete_portfolio_item(item):
        item.delete()


class StudentSocialProfileService:

    @staticmethod
    def get_social_profiles(student):
        return StudentSocialProfile.objects.filter(
            student=student
        )

    @staticmethod
    def get_social_profile(student, profile_id):
        return StudentSocialProfile.objects.filter(
            student=student,
            id=profile_id
        ).first()

    @staticmethod
    def create_social_profile(student, validated_data):
        return StudentSocialProfile.objects.create(
            student=student,
            **validated_data
        )

    @staticmethod
    def update_social_profile(profile, validated_data):
        for field, value in validated_data.items():
            setattr(profile, field, value)

        profile.save()
        return profile

    @staticmethod
    def delete_social_profile(profile):
        profile.delete()


# ==========================================
# STUDENT PROFILE MEDIA SERVICE
# ==========================================

class StudentProfileMediaService:

    @staticmethod
    def get_profile_media(student):
        return ProfileMedia.objects.filter(
            student=student
        ).first()

    @staticmethod
    def create_or_update_profile_media(student, validated_data):
        profile_media, created = ProfileMedia.objects.get_or_create(
            student=student
        )

        old_video = None

        # Keep the old video reference before replacing it
        if (
            "introduction_video" in validated_data
            and profile_media.introduction_video
        ):
            old_video = profile_media.introduction_video

        # Update fields
        for field, value in validated_data.items():
            setattr(profile_media, field, value)

        profile_media.save()

        # Delete old video after successful replacement
        if (
            old_video
            and "introduction_video" in validated_data
            and old_video.name != profile_media.introduction_video.name
        ):
            old_video.delete(save=False)

        return profile_media, created

    @staticmethod
    def delete_profile_media(profile_media):
        if profile_media.introduction_video:
            profile_media.introduction_video.delete(save=False)

        profile_media.delete()
