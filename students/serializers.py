from rest_framework import serializers
from datetime import date
from pathlib import Path
from django.utils import timezone
from .models import (
    StudentProfile,
    StudentVerification,
    University,
    Department,
    StudentEducation,
    Interest,
    PortfolioItem,
    StudentSocialProfile,
    ProfileMedia,
)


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

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "university"]





class StudentEducationSerializer(serializers.ModelSerializer):
    university_name = serializers.CharField(
        source="university.name",
        read_only=True
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True
    )

    class Meta:
        model = StudentEducation
        fields = [
            "id",
            "education_type",
            "institution_name",
            "university",
            "university_name",
            "department",
            "department_name",
            "degree",
            "start_year",
            "end_year",
            "is_current",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        education_type = attrs.get(
            "education_type",
            getattr(self.instance, "education_type", None)
        )

        university = attrs.get(
            "university",
            getattr(self.instance, "university", None)
        )

        department = attrs.get(
            "department",
            getattr(self.instance, "department", None)
        )

        institution_name = attrs.get(
            "institution_name",
            getattr(self.instance, "institution_name", "")
        )

        is_current = attrs.get(
            "is_current",
            getattr(self.instance, "is_current", False)
        )

        start_year = attrs.get(
            "start_year",
            getattr(self.instance, "start_year", None)
        )

        end_year = attrs.get(
            "end_year",
            getattr(self.instance, "end_year", None)
        )

        current_year = timezone.now().year

        if education_type == StudentEducation.EducationType.UNIVERSITY:
            if not university:
                raise serializers.ValidationError({
                    "university": "University is required."
                })

            if not department:
                raise serializers.ValidationError({
                    "department": "Department is required."
                })

            if department.university_id != university.id:
                raise serializers.ValidationError({
                    "department": "This department does not belong to the selected university."
                })

            if not university.is_active:
                raise serializers.ValidationError({
                    "university": "Selected university is inactive."
                })

            if not department.is_active:
                raise serializers.ValidationError({
                    "department": "Selected department is inactive."
                })

            if institution_name:
                attrs["institution_name"] = ""

        elif education_type in [
            StudentEducation.EducationType.SCHOOL,
            StudentEducation.EducationType.COLLEGE,
        ]:
            if not institution_name or not institution_name.strip():
                raise serializers.ValidationError({
                    "institution_name": "Institution name is required."
                })

            if university or department:
                raise serializers.ValidationError(
                    "University and department are only allowed for university education."
                )

            if is_current:
                raise serializers.ValidationError({
                    "is_current": "Only university education can be current."
                })

        if start_year and start_year > current_year:
            raise serializers.ValidationError({
                "start_year": "Start year cannot be in the future."
            })

        if end_year and end_year > current_year + 10:
            raise serializers.ValidationError({
                "end_year": "End year is too far in the future."
            })

        if end_year and start_year and end_year < start_year:
            raise serializers.ValidationError({
                "end_year": "End year cannot be before start year."
            })

        if is_current and end_year:
            raise serializers.ValidationError({
                "end_year": "Current education should not have an end year."
            })

        return attrs


# ==========================================
# SKILL SERIALIZER
# ==========================================

class StudentSkillSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    level = serializers.ChoiceField(
        choices=[
            ("BEGINNER", "Beginner"),
            ("INTERMEDIATE", "Intermediate"),
            ("ADVANCED", "Advanced"),
            ("EXPERT", "Expert"),
        ]
    )

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Skill name cannot be empty."
            )

        return value


# ==========================================
# INTEREST SERIALIZER
# ==========================================

class InterestSerializer(serializers.ModelSerializer):

    class Meta:
        model = Interest
        fields = [
            "id",
            "name",
            "slug",
            "description",
        ]


# ==========================================
# STUDENT SKILLS & INTERESTS SERIALIZER
# ==========================================

class StudentSkillsInterestsSerializer(serializers.ModelSerializer):

    skills = serializers.ListField(
        child=serializers.JSONField(),
        required=False
    )

    interests = InterestSerializer(
        many=True,
        read_only=True
    )

    interest_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Interest.objects.filter(is_active=True),
        source="interests",
        write_only=True,
        required=False
    )

    class Meta:
        model = StudentProfile
        fields = [
            "skills",
            "interests",
            "interest_ids",
        ]

    def validate_skills(self, value):
        validated_skills = []
        seen_names = set()

        skill_serializer = StudentSkillSerializer()

        for skill in value:

            # Backward compatibility:
            # Old skills were stored as strings.
            if isinstance(skill, str):
                skill = {
                    "name": skill,
                    "level": "BEGINNER",
                }

            serializer = StudentSkillSerializer(data=skill)
            serializer.is_valid(raise_exception=True)

            skill_data = serializer.validated_data
            name_key = skill_data["name"].casefold()

            if name_key in seen_names:
                raise serializers.ValidationError(
                    f"Duplicate skill: {skill_data['name']}"
                )

            seen_names.add(name_key)
            validated_skills.append(skill_data)

        return validated_skills



# ==========================================
# STUDENT SOCIAL PROFILE SERIALIZER
# ==========================================

class StudentSocialProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = StudentSocialProfile

        fields = [
            "id",
            "platform",
            "url",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_url(self, value):
        return value.strip()
# ==========================================
# STUDENT PORTFOLIO SERIALIZER
# ==========================================

class PortfolioItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = PortfolioItem

        fields = [
            "id",
            "title",
            "description",
            "project_url",
            "thumbnail",
            "attachment",
            "technologies",
            "is_featured",
            "is_public",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Project title cannot be empty."
            )

        return value

    def validate_technologies(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError(
                "Technologies must be a list."
            )

        cleaned = []
        seen = set()

        for technology in value:
            if not isinstance(technology, str):
                raise serializers.ValidationError(
                    "Each technology must be a string."
                )

            technology = technology.strip()

            if not technology:
                continue

            key = technology.casefold()

            if key not in seen:
                seen.add(key)
                cleaned.append(technology)

        return cleaned

#
# ==========================================
# STUDENT PROFILE MEDIA SERIALIZER
# ==========================================

class ProfileMediaSerializer(serializers.ModelSerializer):

    MAX_VIDEO_SIZE = 50 * 1024 * 1024  # 50 MB

    ALLOWED_VIDEO_EXTENSIONS = [
        ".mp4",
        ".mov",
        ".webm",
    ]

    class Meta:
        model = ProfileMedia

        fields = [
            "id",
            "introduction_video",
            "video_duration",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "video_duration",
            "created_at",
            "updated_at",
        ]

    def validate_introduction_video(self, value):
        if not value:
            return value

        # Validate file extension
        import os

        extension = os.path.splitext(value.name)[1].lower()

        if extension not in self.ALLOWED_VIDEO_EXTENSIONS:
            raise serializers.ValidationError(
                "Only MP4, MOV and WEBM videos are allowed."
            )

        # Validate file size
        if value.size > self.MAX_VIDEO_SIZE:
            raise serializers.ValidationError(
                "Video file size cannot exceed 50 MB."
            )

        return value

    # ==========================================
# ADMIN STUDENT VERIFICATION SERIALIZERS
# ==========================================

class AdminStudentVerificationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(
        source="student.full_name",
        read_only=True
    )

    student_email = serializers.EmailField(
        source="student.user.email",
        read_only=True
    )

    student_phone = serializers.CharField(
        source="student.user.phone",
        read_only=True
    )

    university_name = serializers.CharField(
        source="university.name",
        read_only=True
    )

    reviewed_by_email = serializers.EmailField(
        source="reviewed_by.email",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = StudentVerification
        fields = [
            "id",
            "student",
            "student_name",
            "student_email",
            "student_phone",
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
            "reviewed_by",
            "reviewed_by_email",
            "submitted_at",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminStudentVerificationReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[
            ("UNDER_REVIEW", "Under Review"),
            ("APPROVE", "Approve"),
            ("REJECT", "Reject"),
            ("RESUBMIT_REQUIRED", "Request Resubmission"),
        ]
    )

    review_note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True
    )

    def validate(self, attrs):
        decision = attrs["decision"]
        review_note = attrs.get("review_note", "").strip()

        if decision in ["REJECT", "RESUBMIT_REQUIRED"]:
            if not review_note:
                raise serializers.ValidationError({
                    "review_note": (
                        "A reason is required for rejection or resubmission."
                    )
                })

        attrs["review_note"] = review_note

        return attrs
