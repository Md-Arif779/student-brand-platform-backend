from rest_framework import status
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsPlatformAdmin
from .models import User

from .serializers import (
    BrandRegistrationSerializer,
    CustomTokenRefreshSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    StudentRegistrationSerializer,
    VerifyOTPSerializer,
    ResendOTPSerializer,
    ResetPasswordSerializer,
    AdminUserListSerializer,
    AdminUserDetailSerializer,
    AdminUserStatusSerializer,
)
from .services import AccountService, OTPService


class StudentRegistrationAPIView(APIView):

    def post(self, request):
        serializer = StudentRegistrationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = AccountService.register_student(
            email=serializer.validated_data["email"],
            phone=serializer.validated_data["phone"],
            password=serializer.validated_data["password"],
        )

        return Response(
            {
                "success": True,
                "message": "Student account created successfully.",
                "data": {
                    "id": user.id,
                    "email": user.email,
                    "phone": user.phone,
                    "role": user.role,
                    "is_verified": user.is_verified,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class BrandRegistrationAPIView(APIView):

    def post(self, request):
        serializer = BrandRegistrationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = AccountService.register_brand(
            email=serializer.validated_data["email"],
            phone=serializer.validated_data["phone"],
            password=serializer.validated_data["password"],
        )

        return Response(
            {
                "success": True,
                "message": "Brand account created successfully.",
                "data": {
                    "id": user.id,
                    "email": user.email,
                    "phone": user.phone,
                    "role": user.role,
                    "is_verified": user.is_verified,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "success": True,
                "message": "Login successful.",
                "data": {
                    "user": {
                        "id": user.id,
                        "email": user.email,
                        "phone": user.phone,
                        "role": user.role,
                        "is_verified": user.is_verified,
                    },
                    "tokens": {
                        "refresh": str(refresh),
                        "access": str(refresh.access_token),
                    },
                },
            },
            status=status.HTTP_200_OK,
        )


class CustomTokenRefreshView(TokenRefreshView):
    serializer_class = CustomTokenRefreshSerializer


class LogoutAPIView(APIView):

    def post(self, request):
        serializer = LogoutSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        AccountService.logout(
            refresh_token=serializer.validated_data["refresh"]
        )

        return Response(
            {
                "success": True,
                "message": "Logout successful.",
            },
            status=status.HTTP_200_OK,
        )


class VerifyOTPAPIView(APIView):

    def post(self, request):
        serializer = VerifyOTPSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        try:
            user = User.objects.get(
                email=email
            )
        except User.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "User not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        result = OTPService.verify_account_otp(
            user=user,
            otp=otp,
        )

        if not result["success"]:
            return Response(
                result,
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            result,
            status=status.HTTP_200_OK,
        )

class ResendOTPAPIView(APIView):

    def post(self, request):
        serializer = ResendOTPSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        try:
            user = User.objects.get(
                email=email
            )
        except User.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "User not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.is_verified:
            return Response(
                {
                    "success": False,
                    "message": "Account is already verified.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = (
            OTPService.resend_account_verification_otp(
                user=user
            )
        )

        if not result["success"]:
            return Response(
                {
                    "success": False,
                    "message": result["message"],
                    "remaining_seconds": result[
                        "remaining_seconds"
                    ],
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        return Response(
            {
                "success": True,
                "message": result["message"],
            },
            status=status.HTTP_200_OK,
        )


class ForgotPasswordAPIView(APIView):

    def post(self, request):
        serializer = ForgotPasswordSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        email = serializer.validated_data["email"]

        try:
            user = User.objects.get(
                email=email
            )
        except User.DoesNotExist:
            return Response(
                {
                    "success": True,
                    "message": (
                        "If an account exists with this email, "
                        "a password reset OTP has been sent."
                    ),
                },
                status=status.HTTP_200_OK,
            )

        if not user.is_active:
            return Response(
                {
                    "success": True,
                    "message": (
                        "If an account exists with this email, "
                        "a password reset OTP has been sent."
                    ),
                },
                status=status.HTTP_200_OK,
            )

        cooldown = (
            OTPService.can_request_password_reset_otp(
                user=user
            )
        )

        if not cooldown["allowed"]:
            return Response(
                {
                    "success": False,
                    "message": (
                        "Please wait before requesting "
                        "another password reset OTP."
                    ),
                    "remaining_seconds": (
                        cooldown["remaining_seconds"]
                    ),
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        OTPService.create_password_reset_otp(
            user=user
        )

        return Response(
            {
                "success": True,
                "message": (
                    "If an account exists with this email, "
                    "a password reset OTP has been sent."
                ),
            },
            status=status.HTTP_200_OK,
        )

class ResetPasswordAPIView(APIView):

    def post(self, request):
        serializer = ResetPasswordSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]
        new_password = serializer.validated_data[
            "new_password"
        ]

        try:
            user = User.objects.get(
                email=email
            )
        except User.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Invalid password reset request.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = OTPService.reset_password(
            user=user,
            otp=otp,
            new_password=new_password,
        )

        if not result["success"]:
            return Response(
                result,
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            result,
            status=status.HTTP_200_OK,
        )


class AdminUserListAPIView(APIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        queryset = User.objects.all().order_by("-date_joined")

        role = request.query_params.get("role")
        search = request.query_params.get("search")
        status_filter = request.query_params.get("status")

        if role and role.upper() in User.Role.values:
            queryset = queryset.filter(role=role.upper())

        if status_filter == "active":
            queryset = queryset.filter(is_active=True)
        elif status_filter == "inactive":
            queryset = queryset.filter(is_active=False)

        if search:
            queryset = queryset.filter(
                models.Q(email__icontains=search)
                | models.Q(phone__icontains=search)
            )

        serializer = AdminUserListSerializer(
            queryset,
            many=True,
        )

        return Response({
            "success": True,
            "message": "Users retrieved successfully.",
            "count": queryset.count(),
            "data": serializer.data,
        })


class AdminUserDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request, user_id):
        user = get_object_or_404(User, pk=user_id)

        serializer = AdminUserDetailSerializer(user)

        return Response({
            "success": True,
            "message": "User details retrieved successfully.",
            "data": serializer.data,
        })


class AdminUserStatusAPIView(APIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def patch(self, request, user_id):
        user = get_object_or_404(User, pk=user_id)

        serializer = AdminUserStatusSerializer(
            user,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            "success": True,
            "message": (
                "User activated successfully."
                if user.is_active
                else "User deactivated successfully."
            ),
            "data": AdminUserDetailSerializer(user).data,
        })
