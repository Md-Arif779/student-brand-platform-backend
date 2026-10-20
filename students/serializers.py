from rest_framework import serializers
from datetime import date
from pathlib import Path

from .models import StudentProfile, StudentVerification, University



class StudentProfileSerializer(serializers.ModelSerializer):

    profile_photo = serializers.ImageField(
        required=False,
        allow_null=True,
    )

    class Meta:
        model = StudentProfile

        fields = [
            "id",
            "full_name",
            "profile_photo",
            "date_of_birth",
            "gender",
            "bio",
            "location",
            "skills",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_full_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Full name is required."
            )

        return value

    def validate_bio(self, value):
        return value.strip()

    def validate_location(self, value):
        return value.strip()

    def validate_skills(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError(
                "Skills must be a list."
            )

        cleaned_skills = []

        for skill in value:
            if not isinstance(skill, str):
                raise serializers.ValidationError(
                    "Each skill must be a text value."
                )

            skill = skill.strip()

            if skill and skill not in cleaned_skills:
                cleaned_skills.append(skill)

        return cleaned_skills


class UniversitySerializer(serializers.ModelSerializer):
    class Meta:
        model = University
        fields = ["id", "name"]


class StudentVerificationSerializer(serializers.ModelSerializer):
    university_name = serializers.CharField(
        source="university.name",
        read_only=True,
    )

    class Meta:
        model = StudentVerification
        fields = [
            "id",
            "university",
            "university_name",
            "department",
            "university_student_id",
            "graduation_year",
            "method",
            "university_email",
            "document",
            "status",
            "rejection_reason",
            "submitted_at",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "rejection_reason",
            "submitted_at",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]

    def validate_university(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                "This university is currently unavailable."
            )
        return value

    def validate_graduation_year(self, value):
        current_year = date.today().year

        if value < current_year - 10 or value > current_year + 10:
            raise serializers.ValidationError(
                "Please enter a valid graduation year."
            )
        return value

    def validate_document(self, value):
        if value is None:
            return value

        allowed_extensions = {".pdf", ".jpg", ".jpeg", ".png"}
        extension = Path(value.name).suffix.lower()

        if extension not in allowed_extensions:
            raise serializers.ValidationError(
                "Only PDF, JPG, JPEG, and PNG files are allowed."
            )

        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Document size cannot exceed 5 MB."
            )

        return value

    def validate(self, attrs):
        method = attrs.get(
            "method",
            getattr(self.instance, "method", None),
        )
        university_email = attrs.get(
            "university_email",
            getattr(self.instance, "university_email", ""),
        )
        document = attrs.get(
            "document",
            getattr(self.instance, "document", None),
        )

        if method == StudentVerification.Method.UNIVERSITY_EMAIL:
            if not university_email:
                raise serializers.ValidationError({
                    "university_email": (
                        "University email is required for email verification."
                    )
                })

        elif method in {
            StudentVerification.Method.STUDENT_ID,
            StudentVerification.Method.ENROLLMENT_DOCUMENT,
        }:
            if not document:
                raise serializers.ValidationError({
                    "document": (
                        "Please upload your student ID card or enrollment document."
                    )
                })

        return attrs
