
from django.db import transaction

from .models import BrandProfile


class BrandProfileService:

    @staticmethod
    def get_profile(user):
        return BrandProfile.objects.filter(user=user).first()

    @staticmethod
    @transaction.atomic
    def create_profile(user, validated_data):
        if BrandProfile.objects.filter(user=user).exists():
            raise ValueError("Brand profile already exists.")

        return BrandProfile.objects.create(
            user=user,
            **validated_data,
        )

    @staticmethod
    @transaction.atomic
    def update_profile(profile, validated_data):
        for field, value in validated_data.items():
            setattr(profile, field, value)

        profile.save()
        return profile


    

