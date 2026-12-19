from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from django.core.exceptions import ValidationError
from students.models import StudentProfile
from accounts.permissions import IsPlatformAdmin

from .models import Wallet, WalletTransaction, WithdrawalRequest
from .serializers import (
    WalletSerializer,
    WalletTransactionSerializer,
    AdminWalletSerializer,
    AdminWalletAdjustmentSerializer,
    WithdrawalRequestCreateSerializer,
    WithdrawalRequestSerializer,
)
from .services import WalletService, WithdrawalService

class StudentWalletAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "role", None) != "STUDENT":
            return Response(
                {
                    "success": False,
                    "message": "Only students can access their wallet.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            student = StudentProfile.objects.get(user=request.user)
        except StudentProfile.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Student profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        wallet = WalletService.get_or_create_wallet(student)

        return Response(
            {
                "success": True,
                "message": "Wallet retrieved successfully.",
                "data": WalletSerializer(wallet).data,
            },
            status=status.HTTP_200_OK,
        )


class StudentWalletTransactionAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "role", None) != "STUDENT":
            return Response(
                {
                    "success": False,
                    "message": "Only students can access wallet transactions.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            student = StudentProfile.objects.get(user=request.user)
        except StudentProfile.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Student profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        wallet = Wallet.objects.filter(student=student).first()

        if not wallet:
            return Response(
                {
                    "success": True,
                    "count": 0,
                    "data": [],
                },
                status=status.HTTP_200_OK,
            )

        transactions = WalletTransaction.objects.filter(
            wallet=wallet
        ).order_by("-created_at", "-id")

        paginator = PageNumberPagination()
        paginator.page_size = 20

        page = paginator.paginate_queryset(transactions, request)

        serializer = WalletTransactionSerializer(page, many=True)

        return paginator.get_paginated_response(
            {
                "success": True,
                "count": paginator.page.paginator.count,
                "data": serializer.data,
            }
        )


class AdminWalletListAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        wallets = Wallet.objects.select_related(
            "student",
            "student__user",
        ).order_by("-updated_at")

        return Response(
            {
                "success": True,
                "count": wallets.count(),
                "data": AdminWalletSerializer(
                    wallets,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )

class AdminWalletDetailAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request, student_id):
        wallet = Wallet.objects.select_related(
            "student",
            "student__user",
        ).filter(
            student_id=student_id
        ).first()

        if not wallet:
            return Response(
                {
                    "success": False,
                    "message": "Wallet not found for this student.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                "success": True,
                "message": "Student wallet retrieved successfully.",
                "data": AdminWalletSerializer(wallet).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminWalletTransactionAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request, student_id):
        wallet = Wallet.objects.select_related(
            "student",
            "student__user",
        ).filter(
            student_id=student_id
        ).first()

        if not wallet:
            return Response(
                {
                    "success": False,
                    "message": "Wallet not found for this student.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        transactions = WalletTransaction.objects.filter(
            wallet=wallet
        ).order_by("-created_at", "-id")

        paginator = PageNumberPagination()
        paginator.page_size = 20

        page = paginator.paginate_queryset(transactions, request)

        serializer = WalletTransactionSerializer(page, many=True)

        return paginator.get_paginated_response(
            {
                "success": True,
                "student": {
                    "id": wallet.student.id,
                    "name": wallet.student.full_name,
                    "email": wallet.student.user.email,
                },
                "wallet": AdminWalletSerializer(wallet).data,
                "count": paginator.page.paginator.count,
                "data": serializer.data,
            }
        )

class AdminWalletDetailAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request, student_id):
        wallet = Wallet.objects.select_related(
            "student",
            "student__user",
        ).filter(
            student_id=student_id
        ).first()

        if not wallet:
            return Response(
                {
                    "success": False,
                    "message": "Wallet not found for this student.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                "success": True,
                "message": "Student wallet retrieved successfully.",
                "data": AdminWalletSerializer(wallet).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminWalletTransactionAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request, student_id):
        wallet = Wallet.objects.select_related(
            "student",
            "student__user",
        ).filter(
            student_id=student_id
        ).first()

        if not wallet:
            return Response(
                {
                    "success": False,
                    "message": "Wallet not found for this student.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        transactions = WalletTransaction.objects.filter(
            wallet=wallet
        ).order_by("-created_at", "-id")

        paginator = PageNumberPagination()
        paginator.page_size = 20

        page = paginator.paginate_queryset(transactions, request)

        serializer = WalletTransactionSerializer(page, many=True)

        return paginator.get_paginated_response(
            {
                "success": True,
                "student": {
                    "id": wallet.student.id,
                    "name": wallet.student.full_name,
                    "email": wallet.student.user.email,
                },
                "wallet": AdminWalletSerializer(wallet).data,
                "count": paginator.page.paginator.count,
                "data": serializer.data,
            }
        )

class AdminWalletAdjustmentAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request):
        serializer = AdminWalletAdjustmentSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Invalid adjustment data.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data

        try:
            student = StudentProfile.objects.get(
                id=data["student_id"]
            )

            wallet = WalletService.adjust_wallet(
                student=student,
                amount=data["amount"],
                action=data["action"],
                reference=data["reference"],
                reason=data["reason"],
            )

        except StudentProfile.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Student profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as e:
            return Response(
                {
                    "success": False,
                    "message": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": "Wallet adjusted successfully.",
                "data": AdminWalletSerializer(wallet).data,
            },
            status=status.HTTP_200_OK,
        )


class StudentWithdrawalRequestAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "role", None) != "STUDENT":
            return Response(
                {
                    "success": False,
                    "message": "Only students can view withdrawal requests.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            student = StudentProfile.objects.get(user=request.user)
        except StudentProfile.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Student profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        withdrawals = WithdrawalRequest.objects.filter(
            student=student
        ).order_by("-created_at", "-id")

        paginator = PageNumberPagination()
        paginator.page_size = 20
        page = paginator.paginate_queryset(withdrawals, request)

        serializer = WithdrawalRequestSerializer(page, many=True)

        return paginator.get_paginated_response(
            {
                "success": True,
                "data": serializer.data,
            }
        )

    def post(self, request):
        if getattr(request.user, "role", None) != "STUDENT":
            return Response(
                {
                    "success": False,
                    "message": "Only students can request withdrawals.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            student = StudentProfile.objects.get(user=request.user)
        except StudentProfile.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Student profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WithdrawalRequestCreateSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Invalid withdrawal request.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data

        try:
            withdrawal = WithdrawalService.create_request(
                student=student,
                amount=data["amount"],
                payment_method=data["payment_method"],
                account_reference=data["account_reference"],
            )
        except ValidationError as e:
            return Response(
                {
                    "success": False,
                    "message": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": "Withdrawal request created successfully.",
                "data": WithdrawalRequestSerializer(withdrawal).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminWithdrawalRequestListAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        withdrawals = WithdrawalRequest.objects.select_related(
            "student",
            "student__user",
            "reviewed_by",
        ).order_by("-created_at", "-id")

        withdrawal_status = request.query_params.get("status")

        if withdrawal_status:
            valid_statuses = [
                choice[0]
                for choice in WithdrawalRequest.STATUS_CHOICES
            ]

            if withdrawal_status not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid withdrawal status filter.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            withdrawals = withdrawals.filter(
                status=withdrawal_status
            )

        paginator = PageNumberPagination()
        paginator.page_size = 20
        page = paginator.paginate_queryset(withdrawals, request)

        serializer = WithdrawalRequestSerializer(page, many=True)

        return paginator.get_paginated_response(
            {
                "success": True,
                "data": serializer.data,
            }
        )


class AdminWithdrawalReviewAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, withdrawal_id):
        action = request.data.get("action")
        admin_note = request.data.get("admin_note", "")
        transaction_reference = request.data.get(
            "transaction_reference", ""
        )

        try:
            if action == "APPROVE":
                withdrawal = WithdrawalService.approve_request(
                    withdrawal_id=withdrawal_id,
                    admin_user=request.user,
                    admin_note=admin_note,
                )
                message = "Withdrawal request approved successfully."

            elif action == "REJECT":
                withdrawal = WithdrawalService.reject_request(
                    withdrawal_id=withdrawal_id,
                    admin_user=request.user,
                    admin_note=admin_note,
                )
                message = "Withdrawal request rejected successfully."

            elif action == "PROCESS":
                withdrawal = WithdrawalService.mark_processing(
                    withdrawal_id=withdrawal_id,
                )
                message = "Withdrawal marked as processing."

            elif action == "COMPLETE":
                withdrawal = WithdrawalService.complete_request(
                    withdrawal_id=withdrawal_id,
                    transaction_reference=transaction_reference,
                )
                message = "Withdrawal completed successfully."

            elif action == "FAIL":
                withdrawal = WithdrawalService.fail_request(
                    withdrawal_id=withdrawal_id,
                    admin_note=admin_note,
                )
                message = "Withdrawal marked as failed."

            else:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid withdrawal action.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        except WithdrawalRequest.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Withdrawal request not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as e:
            return Response(
                {
                    "success": False,
                    "message": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": message,
                "data": WithdrawalRequestSerializer(withdrawal).data,
            },
            status=status.HTTP_200_OK,
        )
