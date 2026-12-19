
from django.conf import settings
from django.db import models


class BrandProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="brand_profile",
    )

    company_name = models.CharField(max_length=255)

    logo = models.ImageField(
        upload_to="brands/logos/",
        blank=True,
        null=True,
    )

    cover_image = models.ImageField(
        upload_to="brands/covers/",
        blank=True,
        null=True,
    )

    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    industry = models.CharField(max_length=120, blank=True)

    contact_person = models.CharField(max_length=150, blank=True)
    contact_person_designation = models.CharField(
    max_length=150,
    blank=True,
    )
    contact_phone = models.CharField(max_length=20, blank=True)
    business_address = models.TextField(blank=True)
    # Additional Business Information

    company_email = models.EmailField(blank=True)

    COMPANY_SIZE_CHOICES = [
        ("1-10", "1-10 Employees"),
        ("11-50", "11-50 Employees"),
        ("51-200", "51-200 Employees"),
        ("201-500", "201-500 Employees"),
        ("500+", "500+ Employees"),
    ]

    company_size = models.CharField(
        max_length=20,
        choices=COMPANY_SIZE_CHOICES,
        blank=True,
    )

    founded_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    company_type = models.CharField(
        max_length=100,
        blank=True,
    )

    country = models.CharField(
        max_length=100,
        blank=True,
    )

    city = models.CharField(
        max_length=100,
        blank=True,
    )

    facebook_url = models.URLField(blank=True)

    linkedin_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.company_name

