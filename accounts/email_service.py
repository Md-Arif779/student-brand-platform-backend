from django.conf import settings
from django.core.mail import send_mail


class EmailService:

    @staticmethod
    def send_account_verification_otp(
        user,
        otp,
    ):
        subject = "Verify Your Student Brand Platform Account"

        message = (
            f"Hello,\n\n"
            f"Your account verification OTP is: {otp}\n\n"
            f"This OTP will expire in 5 minutes.\n\n"
            f"If you did not create this account, "
            f"please ignore this email.\n\n"
            f"Student Brand Platform"
        )

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

    @staticmethod
    def send_password_reset_otp(
        user,
        otp,
    ):
        subject = "Password Reset OTP"

        message = (
            f"Hello,\n\n"
            f"Your password reset OTP is: {otp}\n\n"
            f"This OTP will expire in 5 minutes.\n\n"
            f"If you did not request a password reset, "
            f"please ignore this email.\n\n"
            f"Student Brand Platform"
        )

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )