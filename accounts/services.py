import secrets

from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from .email_service import EmailService

from .models import User


class AccountService:

    @staticmethod
    @transaction.atomic
    def register_student(
        email,
        phone,
        password,
    ):
        user = User.objects.create_user(
            email=email,
            phone=phone,
            role=User.Role.STUDENT,
            password=password,
        )

        OTPService.create_account_verification_otp(
            user=user
        )

        return user

    @staticmethod
    @transaction.atomic
    def register_brand(
        email,
        phone,
        password,
    ):
        user = User.objects.create_user(
            email=email,
            phone=phone,
            role=User.Role.BRAND,
            password=password,
        )

        OTPService.create_account_verification_otp(
            user=user
        )

        return user

    @staticmethod
    def authenticate_user(email, password):
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return None

        if not user.check_password(password):
            return None

        if not user.is_active:
            return None

        return user

    @staticmethod
    def logout(refresh_token):
        token = RefreshToken(refresh_token)
        token.blacklist()


class OTPService:

    OTP_LENGTH = 6
    OTP_EXPIRY_MINUTES = 5

    @staticmethod
    def generate_otp():
        return str(
            secrets.randbelow(900000) + 100000
        )

    @staticmethod
    @transaction.atomic
    def create_account_verification_otp(user):
        from .models import OTPVerification

        OTPVerification.objects.filter(
            user=user,
            purpose=OTPVerification.Purpose.ACCOUNT_VERIFICATION,
            is_used=False,
        ).update(
            is_used=True,
        )

        otp = OTPService.generate_otp()

        verification = OTPVerification.objects.create(
            user=user,
            otp=otp,
            purpose=OTPVerification.Purpose.ACCOUNT_VERIFICATION,
            expires_at=timezone.now()
            + timezone.timedelta(
                minutes=OTPService.OTP_EXPIRY_MINUTES
            ),
        )

        EmailService.send_account_verification_otp(
            user=user,
            otp=otp,
        )

        return verification

    @staticmethod
    @transaction.atomic
    def verify_account_otp(user, otp):
        from .models import OTPVerification

        verification = (
            OTPVerification.objects
            .filter(
                user=user,
                purpose=OTPVerification.Purpose.ACCOUNT_VERIFICATION,
                is_used=False,
            )
            .order_by("-created_at")
            .first()
        )

        if verification is None:
            return {
                "success": False,
                "message": "No active OTP found.",
            }

        if timezone.now() > verification.expires_at:
            verification.is_used = True
            verification.save(
                update_fields=["is_used"]
            )

            return {
                "success": False,
                "message": "OTP has expired.",
            }

        if verification.otp != otp:
            verification.attempts += 1
            verification.save(
                update_fields=["attempts"]
            )

            return {
                "success": False,
                "message": "Invalid OTP.",
            }

        verification.is_used = True
        verification.save(
            update_fields=["is_used"]
        )

        user.is_verified = True
        user.save(
            update_fields=["is_verified"]
        )

        return {
            "success": True,
            "message": "Account verified successfully.",
        }

    @staticmethod
    @transaction.atomic
    def resend_account_verification_otp(user):
        from .models import OTPVerification

        latest_verification = (
            OTPVerification.objects
            .filter(
                user=user,
                purpose=OTPVerification.Purpose.ACCOUNT_VERIFICATION,
            )
            .order_by("-created_at")
            .first()
        )

        if latest_verification is not None:
            cooldown_seconds = 60

            elapsed_seconds = (
                timezone.now()
                - latest_verification.created_at
            ).total_seconds()

            if elapsed_seconds < cooldown_seconds:
                remaining_seconds = int(
                    cooldown_seconds - elapsed_seconds
                )

                return {
                    "success": False,
                    "message": (
                        f"Please wait {remaining_seconds} "
                        "seconds before requesting another OTP."
                    ),
                    "remaining_seconds": remaining_seconds,
                }

        verification = (
            OTPService.create_account_verification_otp(
                user=user
            )
        )

        return {
            "success": True,
            "message": "A new OTP has been generated successfully.",
            "verification": verification,
        }

    @staticmethod
    def can_request_password_reset_otp(user):
        from .models import OTPVerification

        latest_verification = (
            OTPVerification.objects
            .filter(
                user=user,
                purpose=OTPVerification.Purpose.PASSWORD_RESET,
            )
            .order_by("-created_at")
            .first()
        )

        if latest_verification is None:
            return {
                "allowed": True,
                "remaining_seconds": 0,
            }

        cooldown_seconds = 60

        elapsed_seconds = (
            timezone.now()
            - latest_verification.created_at
        ).total_seconds()

        if elapsed_seconds >= cooldown_seconds:
            return {
                "allowed": True,
                "remaining_seconds": 0,
            }

        remaining_seconds = int(
            cooldown_seconds - elapsed_seconds
        )

        return {
            "allowed": False,
            "remaining_seconds": remaining_seconds,
        }

    @staticmethod
    @transaction.atomic
    def create_password_reset_otp(user):
        from .models import OTPVerification

        OTPVerification.objects.filter(
            user=user,
            purpose=OTPVerification.Purpose.PASSWORD_RESET,
            is_used=False,
        ).update(
            is_used=True,
        )

        otp = OTPService.generate_otp()

        verification = OTPVerification.objects.create(
            user=user,
            otp=otp,
            purpose=OTPVerification.Purpose.PASSWORD_RESET,
            expires_at=timezone.now()
            + timezone.timedelta(
                minutes=OTPService.OTP_EXPIRY_MINUTES
            ),
        )

        EmailService.send_password_reset_otp(
            user=user,
            otp=otp,
        )

        return verification
    
    @staticmethod
    @transaction.atomic
    def reset_password(
        user,
        otp,
        new_password,
    ):
        from .models import OTPVerification

        verification = (
            OTPVerification.objects
            .filter(
                user=user,
                purpose=OTPVerification.Purpose.PASSWORD_RESET,
                is_used=False,
            )
            .order_by("-created_at")
            .first()
        )

        if verification is None:
            return {
                "success": False,
                "message": "No active password reset OTP found.",
            }

        if timezone.now() > verification.expires_at:
            verification.is_used = True

            verification.save(
                update_fields=["is_used"]
            )

            return {
                "success": False,
                "message": "OTP has expired.",
            }

        if verification.otp != otp:
            verification.attempts += 1

            verification.save(
                update_fields=["attempts"]
            )

            return {
                "success": False,
                "message": "Invalid OTP.",
            }

        user.set_password(new_password)

        user.save(
            update_fields=["password"]
        )

        verification.is_used = True

        verification.save(
            update_fields=["is_used"]
        )

        return {
            "success": True,
            "message": "Password reset successfully.",
        }