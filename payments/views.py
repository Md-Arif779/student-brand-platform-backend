
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status

from accounts.permissions import IsPlatformAdmin
from brands.models import BrandProfile
from packages.models import Subscription
from gigs.models import Gig

from .models import Payment, Refund
from .services import PaymentService, RefundService
from .serializers import (
    PaymentSerializer,
    AdminPaymentSerializer,
    RefundRequestSerializer,
    RefundSerializer,
    AdminRefundSerializer,
)


# =========================================================
# Shared SSLCommerz Success Processing
# =========================================================

def process_sslcommerz_success(request):

    tran_id = request.data.get("tran_id")
    val_id = request.data.get("val_id")

    if not tran_id or not val_id:
        return Response(
            {
                "success": False,
                "message": "Transaction ID or validation ID is missing.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:

        payment = Payment.objects.get(
            tran_id=tran_id
        )

        # Fetch transaction directly from SSLCommerz.
        gateway_data = (
            PaymentService.fetch_verified_gateway_data(
                val_id
            )
        )

        # Confirm the gateway response belongs to this payment.
        if gateway_data.get("tran_id") != payment.tran_id:
            return Response(
                {
                    "success": False,
                    "message": "Transaction ID mismatch.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if gateway_data.get("val_id") != val_id:
            return Response(
                {
                    "success": False,
                    "message": "Validation ID mismatch.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment = PaymentService.process_verified_payment(
            payment_id=payment.id,
            gateway_data=gateway_data,
        )

        return Response(
            {
                "success": True,
                "message": "Payment verified successfully.",
                "data": PaymentSerializer(payment).data,
            },
            status=status.HTTP_200_OK,
        )

    except Payment.DoesNotExist:

        return Response(
            {
                "success": False,
                "message": "Payment transaction not found.",
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    except ValidationError as error:

        return Response(
            {
                "success": False,
                "message": str(error),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


def reconcile_sslcommerz_callback(request):

    tran_id = request.data.get("tran_id")

    if not tran_id:
        return Response(
            {
                "success": False,
                "message": "Transaction ID is missing.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:

        payment = Payment.objects.get(
            tran_id=tran_id
        )

        payment = PaymentService.reconcile_gateway_callback(
            payment_id=payment.id
        )

        return Response(
            {
                "success": True,
                "message": "Gateway transaction checked successfully.",
                "data": PaymentSerializer(payment).data,
            },
            status=status.HTTP_200_OK,
        )

    except Payment.DoesNotExist:

        return Response(
            {
                "success": False,
                "message": "Payment transaction not found.",
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    except ValidationError as error:

        return Response(
            {
                "success": False,
                "message": str(error),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# =========================================================
# 1. Membership Payment Creation
# =========================================================

class MembershipPaymentCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, subscription_id):

        if request.user.role != "BRAND":
            return Response(
                {
                    "success": False,
                    "message": "Only brands can make membership payments.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:

            brand = BrandProfile.objects.get(
                user=request.user
            )

            subscription = Subscription.objects.get(
                id=subscription_id,
                brand=brand,
            )

            payment = PaymentService.create_membership_payment(
                subscription=subscription,
                brand=brand,
            )

            payment = PaymentService.create_gateway_session(
                payment
            )

            return Response(
                {
                    "success": True,
                    "message": "Membership checkout session created successfully.",
                    "data": {
                        **PaymentSerializer(payment).data,
                        "checkout_url": payment.gateway_page_url,
                    },
                },
                status=status.HTTP_200_OK,
            )

        except (
            BrandProfile.DoesNotExist,
            Subscription.DoesNotExist,
        ):

            return Response(
                {
                    "success": False,
                    "message": "Brand or subscription not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as error:

            return Response(
                {
                    "success": False,
                    "message": str(error),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


# =========================================================
# 2. GIG Funding Payment Creation
# =========================================================

class GigFundingPaymentCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, gig_id):

        if request.user.role != "BRAND":
            return Response(
                {
                    "success": False,
                    "message": "Only brands can fund GIGs.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:

            brand = BrandProfile.objects.get(
                user=request.user
            )

            gig = Gig.objects.get(
                id=gig_id,
                brand=brand,
            )

            payment = PaymentService.create_gig_funding_payment(
                gig=gig,
                brand=brand,
            )

            payment = PaymentService.create_gateway_session(
                payment
            )

            return Response(
                {
                    "success": True,
                    "message": "GIG funding checkout session created successfully.",
                    "data": {
                        **PaymentSerializer(payment).data,
                        "checkout_url": payment.gateway_page_url,
                    },
                },
                status=status.HTTP_200_OK,
            )

        except (
            BrandProfile.DoesNotExist,
            Gig.DoesNotExist,
        ):

            return Response(
                {
                    "success": False,
                    "message": "Brand or GIG not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as error:

            return Response(
                {
                    "success": False,
                    "message": str(error),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


# =========================================================
# 3. Brand Payment History
# =========================================================

class PaymentHistoryAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != "BRAND":
            return Response(
                {
                    "success": False,
                    "message": "Only brands can access payment history.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:

            brand = BrandProfile.objects.get(
                user=request.user
            )

        except BrandProfile.DoesNotExist:

            return Response(
                {
                    "success": False,
                    "message": "Brand profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        payments = Payment.objects.filter(
            Q(subscription__brand=brand)
            | Q(gig__brand=brand)
        ).order_by("-created_at")

        return Response(
            {
                "success": True,
                "message": "Payment history retrieved successfully.",
                "count": payments.count(),
                "data": PaymentSerializer(
                    payments,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# 4. Admin Payment Monitoring
# =========================================================

class AdminPaymentListAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get(self, request):

        payments = Payment.objects.select_related(
            "subscription__brand__user",
            "gig__brand__user",
        ).order_by("-created_at")

        payment_type = request.query_params.get(
            "payment_type"
        )

        payment_status = request.query_params.get(
            "status"
        )

        valid_payment_types = [
            "MEMBERSHIP",
            "GIG_FUNDING",
        ]

        valid_statuses = [
            "PENDING",
            "SUCCESS",
            "FAILED",
            "CANCELLED",
            "REFUNDED",
        ]

        if payment_type:

            if payment_type not in valid_payment_types:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid payment type.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            payments = payments.filter(
                payment_type=payment_type
            )

        if payment_status:

            if payment_status not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid payment status.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            payments = payments.filter(
                status=payment_status
            )

        return Response(
            {
                "success": True,
                "message": "Payment list retrieved successfully.",
                "count": payments.count(),
                "data": AdminPaymentSerializer(
                    payments,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# 5. SSLCommerz Success Callback
# =========================================================

class SSLCommerzSuccessCallbackAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        return process_sslcommerz_success(request)



# =========================================================
# SSLCommerz IPN Callback
# =========================================================

class SSLCommerzIPNCallbackAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        # 1. Verify SSLCommerz IPN signature
        is_valid_signature = (
            PaymentService.verify_sslcommerz_ipn_signature(
                request.data
            )
        )

        if not is_valid_signature:
            return Response(
                {
                    "success": False,
                    "message": "Invalid IPN signature.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Get transaction information
        tran_id = request.data.get("tran_id")
        gateway_status = str(
            request.data.get("status", "")
        ).upper()

        if not tran_id:
            return Response(
                {
                    "success": False,
                    "message": "Transaction ID is missing.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 3. Process successful IPN through server-side reconciliation
        if gateway_status in ["VALID", "VALIDATED"]:
            return reconcile_sslcommerz_callback(request)

        # 4. Other signed statuses will be handled separately
        return Response(
            {
                "success": True,
                "message": "IPN signature verified. Status processing is pending.",
                "gateway_status": gateway_status,
                "tran_id": tran_id,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# SSLCommerz Fail Callback
# =========================================================

class SSLCommerzFailCallbackAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        return reconcile_sslcommerz_callback(request)


# =========================================================
# SSLCommerz Cancel Callback
# =========================================================

class SSLCommerzCancelCallbackAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        return reconcile_sslcommerz_callback(request)


# =========================================================
# 6. Brand Refund Request
# =========================================================

class BrandRefundRequestAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, payment_id):

        if request.user.role != "BRAND":
            return Response(
                {
                    "success": False,
                    "message": "Only brands can request refunds.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = RefundRequestSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            brand = BrandProfile.objects.get(user=request.user)

            payment = Payment.objects.get(
                Q(subscription__brand=brand)
                | Q(gig__brand=brand),
                id=payment_id,
            )

            refund = RefundService.create_refund_request(
                payment=payment,
                brand=brand,
                requested_by=request.user,
                amount=serializer.validated_data["amount"],
                reason=serializer.validated_data["reason"],
            )

            return Response(
                {
                    "success": True,
                    "message": "Refund request submitted successfully.",
                    "data": RefundSerializer(refund).data,
                },
                status=status.HTTP_201_CREATED,
            )

        except (BrandProfile.DoesNotExist, Payment.DoesNotExist):
            return Response(
                {
                    "success": False,
                    "message": "Brand or payment not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as error:
            return Response(
                {
                    "success": False,
                    "message": str(error),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


# =========================================================
# 7. Brand Refund History
# =========================================================

class BrandRefundHistoryAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != "BRAND":
            return Response(
                {
                    "success": False,
                    "message": "Only brands can access refund history.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            brand = BrandProfile.objects.get(user=request.user)

        except BrandProfile.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Brand profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        refunds = Refund.objects.filter(
            Q(payment__subscription__brand=brand)
            | Q(payment__gig__brand=brand)
        ).select_related("payment").order_by("-created_at")

        return Response(
            {
                "success": True,
                "count": refunds.count(),
                "data": RefundSerializer(
                    refunds,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# 8. Admin Refund List
# =========================================================

class AdminRefundListAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get(self, request):

        refunds = Refund.objects.select_related(
            "payment",
            "payment__subscription__brand__user",
            "payment__gig__brand__user",
            "requested_by",
            "reviewed_by",
        )

        refund_status = request.query_params.get("status")

        valid_statuses = [
            "PENDING",
            "APPROVED",
            "REJECTED",
            "PROCESSING",
            "COMPLETED",
            "FAILED",
        ]

        if refund_status:

            if refund_status not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid refund status.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            refunds = refunds.filter(status=refund_status)

        return Response(
            {
                "success": True,
                "count": refunds.count(),
                "data": AdminRefundSerializer(
                    refunds,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# 9. Admin Approve / Reject Refund
# =========================================================

class AdminRefundReviewAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def post(self, request, refund_id):

        action = str(request.data.get("action", "")).upper()
        admin_note = request.data.get("admin_note", "")

        try:

            if action == "APPROVE":
                refund = RefundService.approve_refund(
                    refund_id=refund_id,
                    admin_user=request.user,
                    admin_note=admin_note,
                )

            elif action == "REJECT":
                refund = RefundService.reject_refund(
                    refund_id=refund_id,
                    admin_user=request.user,
                    admin_note=admin_note,
                )

            else:
                return Response(
                    {
                        "success": False,
                        "message": "Action must be APPROVE or REJECT.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            return Response(
                {
                    "success": True,
                    "message": (
                                        "Refund approved successfully."
                                        if action == "APPROVE"
                                        else "Refund rejected successfully."
                                    ),
                    "data": AdminRefundSerializer(refund).data,
                },
                status=status.HTTP_200_OK,
            )

        except Refund.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Refund request not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as error:
            return Response(
                {
                    "success": False,
                    "message": str(error),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


# =========================================================
# 10. Admin Start Refund Processing
# =========================================================

class AdminRefundProcessingAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def post(self, request, refund_id):

        try:
            refund = RefundService.mark_refund_processing(
                refund_id=refund_id,
            )

            return Response(
                {
                    "success": True,
                    "message": "Refund processing started.",
                    "data": AdminRefundSerializer(refund).data,
                },
                status=status.HTTP_200_OK,
            )

        except Refund.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Refund request not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as error:
            return Response(
                {
                    "success": False,
                    "message": str(error),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


# =========================================================
# 11. Admin Complete / Fail Refund
# =========================================================

class AdminRefundCompletionAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def post(self, request, refund_id):

        gateway_refund_id = request.data.get("gateway_refund_id")
        gateway_response = request.data.get("gateway_response", {})

        if not isinstance(gateway_refund_id, str) or not gateway_refund_id.strip():
            return Response(
                {
                    "success": False,
                    "message": "A refund transaction reference is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(gateway_response, dict):
            return Response(
                {
                    "success": False,
                    "message": "Gateway response must be an object.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refund = RefundService.complete_refund(
                refund_id=refund_id,
                gateway_refund_id=gateway_refund_id.strip(),
                gateway_response=gateway_response,
            )

            return Response(
                {
                    "success": True,
                    "message": "Refund marked as completed.",
                    "data": AdminRefundSerializer(refund).data,
                },
                status=status.HTTP_200_OK,
            )

        except Refund.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Refund request not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as error:
            return Response(
                {
                    "success": False,
                    "message": str(error),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminRefundFailureAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def post(self, request, refund_id):

        admin_note = request.data.get("admin_note", "")

        try:
            refund = RefundService.fail_refund(
                refund_id=refund_id,
                admin_note=admin_note,
            )

            return Response(
                {
                    "success": True,
                    "message": "Refund marked as failed.",
                    "data": AdminRefundSerializer(refund).data,
                },
                status=status.HTTP_200_OK,
            )

        except Refund.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Refund request not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except ValidationError as error:
            return Response(
                {
                    "success": False,
                    "message": str(error),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
