from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):

    def create_user(self, email, phone, role, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required.")

        if not phone:
            raise ValueError("Phone is required.")

        if not role:
            raise ValueError("Role is required.")

        email = self.normalize_email(email)

        user = self.model(
            email=email,
            phone=phone,
            role=role,
            **extra_fields,
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, phone, password=None, **extra_fields):
        extra_fields["role"] = User.Role.ADMIN
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        extra_fields["is_active"] = True
        extra_fields["is_verified"] = True

        return self.create_user(
            email=email,
            phone=phone,
            password=password,
            **extra_fields,
        )


class User(AbstractBaseUser, PermissionsMixin):

    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        BRAND = "BRAND", "Brand"
        ADMIN = "ADMIN", "Admin"

    email = models.EmailField(
        unique=True,
        db_index=True,
    )

    phone = models.CharField(
        max_length=20,
        unique=True,
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
    )

    is_active = models.BooleanField(
        default=True,
    )

    is_verified = models.BooleanField(
        default=False,
    )

    is_staff = models.BooleanField(
        default=False,
    )

    date_joined = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    objects = UserManager()

    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = ["phone"]

    def __str__(self):
        return f"{self.email} ({self.role})"


class OTPVerification(models.Model):

    class Purpose(models.TextChoices):
        ACCOUNT_VERIFICATION = (
            "ACCOUNT_VERIFICATION",
            "Account Verification",
        )

        PASSWORD_RESET = (
            "PASSWORD_RESET",
            "Password Reset",
        )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="otp_verifications",
    )

    otp = models.CharField(
        max_length=6,
    )

    purpose = models.CharField(
        max_length=50,
        choices=Purpose.choices,
        default=Purpose.ACCOUNT_VERIFICATION,
    )

    expires_at = models.DateTimeField()

    is_used = models.BooleanField(
        default=False,
    )

    attempts = models.PositiveIntegerField(
        default=0,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f"{self.user.email} - {self.purpose}"