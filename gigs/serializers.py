from django.utils import timezone
from rest_framework import serializers
from commissions.services import CommissionService
from .models import (
    GigCategory,
    Gig,
    GigDeliverable,
    GigModerationHistory,
    GigApplication,
    
)
from students.models import (
    StudentProfile,
    StudentEducation,
    StudentVerification,
    Interest,
    PortfolioItem,
    StudentSocialProfile,
    ProfileMedia,
)

class GigCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = GigCategory
        fields = (
            "id",
            "name",
            "slug",
            "description",
        )
        read_only_fields = fields



class GigDeliverableSerializer(serializers.ModelSerializer):

    class Meta:
        model = GigDeliverable
        fields = (
            "id",
            "title",
            "description",
            "quantity",
            "sort_order",
        )
        read_only_fields = (
            "id",
            "brand",
            "brand_name",
            "category_name",
            "moderation_history",
            "status",
            "reviewer",
            "reviewed_at",
            "moderation_note",
            "created_at",
            "updated_at",
        )

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Deliverable quantity must be at least 1."
            )
        return value



class GigModerationHistorySerializer(serializers.ModelSerializer):

    performed_by_email = serializers.EmailField(
        source="performed_by.email",
        read_only=True,
        default=None,
    )

    class Meta:
        model = GigModerationHistory
        fields = (
            "id",
            "action",
            "performed_by",
            "performed_by_email",
            "note",
            "created_at",
        )
        read_only_fields = fields



class GigSerializer(serializers.ModelSerializer):
    gross_compensation = serializers.SerializerMethodField()
    commission_rate = serializers.SerializerMethodField()
    commission_amount = serializers.SerializerMethodField()
    student_net_earning = serializers.SerializerMethodField()
    brand_name = serializers.CharField(
        source="brand.company_name",
        read_only=True,
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    deliverables_list = GigDeliverableSerializer(
        many=True,
        required=False,
    )

    moderation_history = GigModerationHistorySerializer(
        many=True,
        read_only=True,
    )
    def get_commission_data(self, obj):
        if not hasattr(self, "_commission_data_cache"):
            self._commission_data_cache = {}

        if obj.pk not in self._commission_data_cache:
            try:
                gross_amount = (
                    CommissionService.calculate_gross_per_student(obj)
                )

                self._commission_data_cache[obj.pk] = (
                    CommissionService.calculate_commission(
                        gross_amount=gross_amount,
                        gig=obj,
                    )
                )

            except Exception:
                self._commission_data_cache[obj.pk] = None

        return self._commission_data_cache[obj.pk]

    def get_gross_compensation(self, obj):
        data = self.get_commission_data(obj)
        return data["gross_amount"] if data else None

    def get_commission_rate(self, obj):
        data = self.get_commission_data(obj)
        return data["commission_rate"] if data else None

    def get_commission_amount(self, obj):
        data = self.get_commission_data(obj)
        return data["commission_amount"] if data else None

    def get_student_net_earning(self, obj):
        data = self.get_commission_data(obj)
        return data["net_amount"] if data else None

    def get_fields(self):

        fields = super().get_fields()

        request = self.context.get("request")

        if not request:
            fields.pop("moderation_history", None)
            return fields

        user = request.user

        is_admin = (
            user.is_authenticated
            and (
                user.is_superuser
                or getattr(user, "role", None) == "ADMIN"
            )
        )

        is_own_brand_gig = (
            user.is_authenticated
            and getattr(user, "role", None) == "BRAND"
            and hasattr(user, "brand_profile")
            and self.instance is not None
            and self.instance.brand_id == user.brand_profile.id
        )

        if not is_admin and not is_own_brand_gig:
            fields.pop("moderation_history", None)

        return fields

    class Meta:

        model = Gig

        fields = (
            "id",
            "brand",
            "brand_name",
            "category",
            "category_name",
            "title",
            "description",
            "requirements",
            "work_mode",
            "country",
            "city",
            "area",
            "gig_type",
            "subscription",
            "application_deadline",
            "work_start_date",
            "submission_deadline",
            "required_students",
            "applicant_limit",
            "compensation_type",
            "compensation_amount",
            "gross_compensation",
            "commission_rate",
            "commission_amount",
            "student_net_earning",
            "currency",
            "payment_terms",
            "deliverables",
            "deliverables_list",
            "revision_policy",
            "cancellation_rules",
            "status",
            "reviewer",
            "reviewed_at",
            "moderation_note",
            "moderation_history",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "brand",
            "brand_name",
            "category_name",
            "subscription",
            "moderation_history",
            "status",
            "reviewer",
            "reviewed_at",
            "moderation_note",
            "created_at",
            "updated_at",
        )

    def validate_category(self, value):

        if not value.is_active:
            raise serializers.ValidationError(
                "This GIG category is not active."
            )

        return value

    def validate_application_deadline(self, value):

        if value <= timezone.now():
            raise serializers.ValidationError(
                "Application deadline must be in the future."
            )

        return value

    def validate_work_start_date(self, value):

        if value < timezone.localdate():
            raise serializers.ValidationError(
                "Work start date cannot be in the past."
            )

        return value

    def validate_submission_deadline(self, value):

        if value < timezone.localdate():
            raise serializers.ValidationError(
                "Submission deadline cannot be in the past."
            )

        return value

    def validate(self, attrs):

        # Deliverables validation

        deliverables = attrs.get("deliverables_list")

        if self.instance is None and not deliverables:
            raise serializers.ValidationError({
                "deliverables_list": (
                    "At least one deliverable is required when creating a GIG."
                )
            })

        if deliverables is not None and not deliverables:
            raise serializers.ValidationError({
                "deliverables_list": (
                    "At least one deliverable is required."
                )
            })

        # Date validation

        work_start = attrs.get(
            "work_start_date",
            getattr(self.instance, "work_start_date", None),
        )

        submission_deadline = attrs.get(
            "submission_deadline",
            getattr(self.instance, "submission_deadline", None),
        )

        application_deadline = attrs.get(
            "application_deadline",
            getattr(self.instance, "application_deadline", None),
        )

        if (
            work_start
            and submission_deadline
            and submission_deadline < work_start
        ):
            raise serializers.ValidationError({
                "submission_deadline": (
                    "Submission deadline cannot be before work start date."
                )
            })

        if (
            application_deadline
            and work_start
            and timezone.localtime(application_deadline).date() > work_start
        ):
            raise serializers.ValidationError({
                "application_deadline": (
                    "Application deadline cannot be after work start date."
                )
            })

        # Applicant limit validation

        required_students = attrs.get(
            "required_students",
            getattr(self.instance, "required_students", 1),
        )

        applicant_limit = attrs.get(
            "applicant_limit",
            getattr(self.instance, "applicant_limit", None),
        )

        if (
            applicant_limit is not None
            and applicant_limit < required_students
        ):
            raise serializers.ValidationError({
                "applicant_limit": (
                    "Applicant limit cannot be less than required students."
                )
            })

        if (
            applicant_limit is not None
            and applicant_limit < 1
        ):
            raise serializers.ValidationError({
                "applicant_limit": (
                    "Applicant limit must be at least 1."
                )
            })

        return attrs



class GigApplicationSerializer(serializers.ModelSerializer):

    gig_title = serializers.CharField(
        source="gig.title",
        read_only=True,
    )

    student_name = serializers.CharField(
        source="student.full_name",
        read_only=True,
    )

    student_email = serializers.EmailField(
        source="student.user.email",
        read_only=True,
    )

    class Meta:
        model = GigApplication

        fields = [
            "id",
            "gig",
            "gig_title",
            "student",
            "student_name",
            "student_email",
            "cover_letter",
            "status",
            "brand_note",
            "applied_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "gig",
            "student",
            "status",
            "brand_note",
            "applied_at",
            "updated_at",
        ]

# ==========================================
# BRAND APPLICANT SERIALIZERS
# ==========================================

class BrandApplicantEducationSerializer(serializers.ModelSerializer):

    university_name = serializers.CharField(
        source="university.name",
        read_only=True,
        default=None,
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        default=None,
    )

    class Meta:
        model = StudentEducation
        fields = [
            "education_type",
            "institution_name",
            "university_name",
            "department_name",
            "degree",
            "start_year",
            "end_year",
            "is_current",
        ]


class BrandApplicantInterestSerializer(serializers.ModelSerializer):

    class Meta:
        model = Interest
        fields = ["id", "name", "slug"]


class BrandApplicantPortfolioSerializer(serializers.ModelSerializer):

    class Meta:
        model = PortfolioItem
        fields = [
            "id",
            "title",
            "description",
            "project_url",
            "thumbnail",
            "technologies",
            "is_featured",
        ]


class BrandApplicantSocialProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = StudentSocialProfile
        fields = ["platform", "url"]


class BrandApplicantMediaSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProfileMedia
        fields = [
            "introduction_video",
            "video_duration",
        ]


class BrandApplicantVerificationSerializer(serializers.ModelSerializer):

    university_name = serializers.CharField(
        source="university.name",
        read_only=True,
        default=None,
    )

    class Meta:
        model = StudentVerification
        fields = [
            "university_name",
            "department",
            "graduation_year",
            "status",
        ]


class BrandApplicantProfileSerializer(serializers.ModelSerializer):

    educations = BrandApplicantEducationSerializer(
        many=True,
        read_only=True,
    )

    interests = BrandApplicantInterestSerializer(
        many=True,
        read_only=True,
    )

    portfolio_items = serializers.SerializerMethodField()

    social_profiles = BrandApplicantSocialProfileSerializer(
        many=True,
        read_only=True,
    )

    profile_media = BrandApplicantMediaSerializer(
        read_only=True,
        allow_null=True,
    )

    verification = BrandApplicantVerificationSerializer(
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "full_name",
            "profile_photo",
            "bio",
            "skills",
            "educations",
            "interests",
            "portfolio_items",
            "social_profiles",
            "profile_media",
            "verification",
        ]

    def get_portfolio_items(self, obj):

        public_items = obj.portfolio_items.filter(
            is_public=True,
        )

        return BrandApplicantPortfolioSerializer(
            public_items,
            many=True,
            context=self.context,
        ).data


class BrandGigApplicantSerializer(serializers.ModelSerializer):

    gig_title = serializers.CharField(
        source="gig.title",
        read_only=True,
    )

    student_profile = BrandApplicantProfileSerializer(
        source="student",
        read_only=True,
    )

    class Meta:
        model = GigApplication
        fields = [
            "id",
            "gig",
            "gig_title",
            "student_profile",
            "cover_letter",
            "status",
            "applied_at",
        ]

        read_only_fields = fields