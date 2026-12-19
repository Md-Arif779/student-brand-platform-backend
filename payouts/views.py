from django.shortcuts import render

# Create your views here.

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from accounts.permissions import IsPlatformAdmin
from students.models import StudentProfile

from .models import Payout
from .services import PayoutService
from .serializers import PayoutSerializer, StudentPayoutSerializer


class AdminPayoutCreateAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, contract_id):
        try:
            payout = PayoutService.create_payout(contract_id)

            return Response(
                {
                    "success": True,
                    "message": "Payout created successfully.",
                    "data": PayoutSerializer(payout).data,
                },
                status=status.HTTP_201_CREATED,
            )

        except ValidationError as exc:
            return Response(
                {"success": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except IntegrityError:
            return Response(
                {
                    "success": False,
                    "message": "A payout already exists for this contract.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class StudentPayoutHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "role", None) != "STUDENT":
            return Response(
                {
                    "success": False,
                    "message": "Only students can access payout history.",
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

        payouts = (
            Payout.objects
            .filter(student=student)
            .select_related("contract", "student", "reviewed_by")
        )

        return Response(
            {
                "success": True,
                "count": payouts.count(),
                "data": StudentPayoutSerializer(payouts, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminPayoutListAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        payouts = (
            Payout.objects
            .select_related("contract", "student", "reviewed_by")
        )

        payout_status = request.query_params.get("status")

        if payout_status:
            valid_statuses = dict(Payout.STATUS_CHOICES)

            if payout_status not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid payout status.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            payouts = payouts.filter(status=payout_status)

        return Response(
            {
                "success": True,
                "count": payouts.count(),
                "data": PayoutSerializer(payouts, many=True).data,
            },
            status=status.HTTP_200_OK,
        )



class AdminPayoutReviewAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, payout_id):
        action = request.data.get("action")
        admin_note = request.data.get("admin_note", "")

        if action not in ["APPROVE", "REJECT"]:
            return Response(
                {
                    "success": False,
                    "message": "Action must be APPROVE or REJECT.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(admin_note, str):
            return Response(
                {
                    "success": False,
                    "message": "Admin note must be a string.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if action == "REJECT" and not admin_note.strip():
            return Response(
                {
                    "success": False,
                    "message": "A rejection reason is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            if action == "APPROVE":
                payout = PayoutService.approve_payout(
                    payout_id=payout_id,
                    admin_user=request.user,
                    admin_note=admin_note,
                )
                message = "Payout approved successfully."

            else:
                payout = PayoutService.reject_payout(
                    payout_id=payout_id,
                    admin_user=request.user,
                    admin_note=admin_note,
                )
                message = "Payout rejected successfully."

            return Response(
                {
                    "success": True,
                    "message": message,
                    "data": PayoutSerializer(payout).data,
                },
                status=status.HTTP_200_OK,
            )

        except Payout.DoesNotExist:
            return Response(
                {"success": False, "message": "Payout not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as exc:
            return Response(
                {"success": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminPayoutProcessingAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, payout_id):
        try:
            payout = PayoutService.mark_processing(payout_id)

            return Response(
                {
                    "success": True,
                    "message": "Payout processing started.",
                    "data": PayoutSerializer(payout).data,
                },
                status=status.HTTP_200_OK,
            )

        except Payout.DoesNotExist:
            return Response(
                {"success": False, "message": "Payout not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as exc:
            return Response(
                {"success": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminPayoutCompletionAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, payout_id):
        transaction_reference = request.data.get("transaction_reference")
        payment_method = request.data.get("payment_method")
        account_reference = request.data.get("account_reference", "")

        if payment_method not in dict(Payout.PAYMENT_METHOD_CHOICES):
            return Response(
                {
                    "success": False,
                    "message": "A valid payment_method is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payout = PayoutService.complete_payout(
                payout_id=payout_id,
                transaction_reference=transaction_reference,
                payment_method=payment_method,
                account_reference=account_reference,
            )

            return Response(
                {
                    "success": True,
                    "message": "Payout marked as completed.",
                    "data": PayoutSerializer(payout).data,
                },
                status=status.HTTP_200_OK,
            )

        except Payout.DoesNotExist:
            return Response(
                {"success": False, "message": "Payout not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as exc:
            return Response(
                {"success": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except IntegrityError:
            return Response(
                {
                    "success": False,
                    "message": "This transaction reference is already in use.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminPayoutFailureAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request, payout_id):
        admin_note = request.data.get("admin_note", "")

        try:
            payout = PayoutService.fail_payout(
                payout_id=payout_id,
                admin_note=admin_note,
            )

            return Response(
                {
                    "success": True,
                    "message": "Payout marked as failed.",
                    "data": PayoutSerializer(payout).data,
                },
                status=status.HTTP_200_OK,
            )

        except Payout.DoesNotExist:
            return Response(
                {"success": False, "message": "Payout not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as exc:
            return Response(
                {"success": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
