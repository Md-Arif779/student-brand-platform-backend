
from django.conf import settings
from django.db import models
from django.db.models import Q


# ==========================================
# UNIVERSITY
# ==========================================

class University(models.Model):
    name = models.CharField(max_length=200, unique=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Universities"

    def __str__(self):
        return self.name


# ==========================================
# DEPARTMENT
# ==========================================

class Department(models.Model):
    university = models.ForeignKey(
        University,
        on_delete=models.CASCADE,
        related_name="departments"
    )

    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["university", "name"],
                name="unique_department_per_university"
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.university.name}"


# ==========================================
# STUDENT PROFILE
# ==========================================

class StudentProfile(models.Model):

    class Gender(models.TextChoices):
        MALE = "MALE", "Male"
        FEMALE = "FEMALE", "Female"
        OTHER = "OTHER", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile"
    )

    full_name = models.CharField(max_length=150)

    profile_photo = models.ImageField(
        upload_to="students/profile/",
        blank=True,
        null=True
    )

    date_of_birth = models.DateField(
        blank=True,
        null=True
    )

    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        blank=True
    )

    bio = models.TextField(blank=True)

    location = models.CharField(
        max_length=150,
        blank=True
    )

    skills = models.JSONField(
        default=list,
        blank=True
    )
    interests = models.ManyToManyField(
    "Interest",
    blank=True,
    related_name="students"
)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name

# ==========================================
# STUDENT INTEREST
# ==========================================

class Interest(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Interest"
        verbose_name_plural = "Interests"

    def __str__(self):
        return self.name


# ==========================================
# STUDENT EDUCATION
# ==========================================

class StudentEducation(models.Model):

    class EducationType(models.TextChoices):
        SCHOOL = "SCHOOL", "School"
        COLLEGE = "COLLEGE", "College"
        UNIVERSITY = "UNIVERSITY", "University"

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="educations"
    )

    education_type = models.CharField(
        max_length=20,
        choices=EducationType.choices
    )

    institution_name = models.CharField(
        max_length=200,
        blank=True
    )

    university = models.ForeignKey(
        University,
        on_delete=models.PROTECT,
        related_name="student_educations",
        null=True,
        blank=True
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="student_educations",
        null=True,
        blank=True
    )

    degree = models.CharField(
        max_length=150,
        blank=True
    )

    start_year = models.PositiveSmallIntegerField()

    end_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True
    )

    is_current = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_current", "-end_year", "-start_year"]

        constraints = [
            models.UniqueConstraint(
                fields=["student"],
                condition=Q(is_current=True),
                name="one_current_education_per_student"
            )
        ]

    def __str__(self):
        institution = (
            self.university.name
            if self.university
            else self.institution_name
        )

        return f"{self.student.full_name} - {institution}"


# ==========================================
# STUDENT VERIFICATION
# ==========================================

class StudentVerification(models.Model):

    class Method(models.TextChoices):
        UNIVERSITY_EMAIL = (
            "UNIVERSITY_EMAIL",
            "University Email"
        )
        STUDENT_ID = (
            "STUDENT_ID",
            "Student ID"
        )
        ENROLLMENT_DOCUMENT = (
            "ENROLLMENT_DOCUMENT",
            "Enrollment Document"
        )

    class Status(models.TextChoices):
        NOT_SUBMITTED = ("NOT_SUBMITTED", "Not Submitted")
        PENDING = ("PENDING", "Pending")
        UNDER_REVIEW = ("UNDER_REVIEW", "Under Review")
        APPROVED = ("APPROVED", "Approved")
        REJECTED = ("REJECTED", "Rejected")
        RESUBMIT_REQUIRED = (
            "RESUBMIT_REQUIRED",
            "Resubmission Required"
        )

    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="verification"
    )

    university = models.ForeignKey(
        University,
        on_delete=models.PROTECT,
        related_name="student_verifications"
    )

    # Keep existing CharField for backward compatibility.
    department = models.CharField(max_length=150)

    university_student_id = models.CharField(max_length=100)

    graduation_year = models.PositiveSmallIntegerField()

    method = models.CharField(
        max_length=30,
        choices=Method.choices
    )

    university_email = models.EmailField(blank=True)

    document = models.FileField(
        upload_to="students/verification/",
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.NOT_SUBMITTED
    )

    rejection_reason = models.TextField(blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_student_verifications"
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.student.full_name} - "
            f"{self.university.name} - {self.status}"
        )


# ==========================================
# STUDENT PORTFOLIO
# ==========================================

class PortfolioItem(models.Model):

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="portfolio_items"
    )

    title = models.CharField(max_length=200)

    description = models.TextField()

    project_url = models.URLField(
        blank=True,
        null=True
    )

    thumbnail = models.ImageField(
        upload_to="students/portfolio/thumbnails/",
        blank=True,
        null=True
    )

    attachment = models.FileField(
        upload_to="students/portfolio/files/",
        blank=True,
        null=True
    )

    technologies = models.JSONField(
        default=list,
        blank=True
    )

    is_featured = models.BooleanField(default=False)

    is_public = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Portfolio Item"
        verbose_name_plural = "Portfolio Items"

    def __str__(self):
        return f"{self.title} - {self.student.full_name}"


# ==========================================
# STUDENT SOCIAL PROFILE
# ==========================================

class StudentSocialProfile(models.Model):

    PLATFORM_CHOICES = [
        ("LINKEDIN", "LinkedIn"),
        ("GITHUB", "GitHub"),
        ("BEHANCE", "Behance"),
        ("DRIBBBLE", "Dribbble"),
        ("FACEBOOK", "Facebook"),
        ("INSTAGRAM", "Instagram"),
        ("YOUTUBE", "YouTube"),
        ("OTHER", "Other"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="social_profiles"
    )

    platform = models.CharField(
        max_length=20,
        choices=PLATFORM_CHOICES
    )

    url = models.URLField(max_length=500)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["platform"]
        verbose_name = "Student Social Profile"
        verbose_name_plural = "Student Social Profiles"
        constraints = [
            models.UniqueConstraint(
                fields=["student", "platform"],
                name="unique_student_social_platform"
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.platform}"


# ==========================================
# STUDENT PROFILE MEDIA
# ==========================================

class ProfileMedia(models.Model):

    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="profile_media"
    )

    introduction_video = models.FileField(
        upload_to="students/profile/videos/",
        blank=True,
        null=True
    )

    video_duration = models.PositiveSmallIntegerField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Student Profile Media"
        verbose_name_plural = "Student Profile Media"

    def __str__(self):
        return f"{self.student.full_name} - Profile Media"
