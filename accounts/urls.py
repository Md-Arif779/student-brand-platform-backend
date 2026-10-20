from django.urls import path

from .views import (
    BrandRegistrationAPIView,
    CustomTokenRefreshView,
    LoginAPIView,
    LogoutAPIView,
    StudentRegistrationAPIView,
    VerifyOTPAPIView,
    ResendOTPAPIView,
    ForgotPasswordAPIView,
    ResetPasswordAPIView,
)


urlpatterns = [
    path(
        "register/student/",
        StudentRegistrationAPIView.as_view(),
        name="register-student",
    ),
    path(
        "register/brand/",
        BrandRegistrationAPIView.as_view(),
        name="register-brand",
    ),
    path(
        "login/",
        LoginAPIView.as_view(),
        name="login",
    ),
    path(
        "refresh/",
        CustomTokenRefreshView.as_view(),
        name="refresh-token",
    ),
    path(
    "logout/",
    LogoutAPIView.as_view(),
    name="logout",
),
path(
    "verify-otp/",
    VerifyOTPAPIView.as_view(),
    name="verify-otp",
),
path(
    "resend-otp/",
    ResendOTPAPIView.as_view(),
    name="resend-otp",
),
    path(
        "forgot-password/",
        ForgotPasswordAPIView.as_view(),
        name="forgot-password",
    ),
        path(
        "reset-password/",
        ResetPasswordAPIView.as_view(),
        name="reset-password",
    ),
]