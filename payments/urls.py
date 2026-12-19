
from django.urls import path

from .views import (
    MembershipPaymentCreateAPIView,
    GigFundingPaymentCreateAPIView,
    PaymentHistoryAPIView,
    AdminPaymentListAPIView,
    SSLCommerzSuccessCallbackAPIView,
    SSLCommerzFailCallbackAPIView,
    SSLCommerzCancelCallbackAPIView,
    SSLCommerzIPNCallbackAPIView,
    BrandRefundRequestAPIView,
    BrandRefundHistoryAPIView,
    AdminRefundListAPIView,
    AdminRefundReviewAPIView,
    AdminRefundProcessingAPIView,
    AdminRefundCompletionAPIView,
    AdminRefundFailureAPIView,
)


urlpatterns = [
    # Brand payment endpoints
    path(
        "membership/<int:subscription_id>/",
        MembershipPaymentCreateAPIView.as_view(),
        name="membership-payment-create",
    ),
    path(
        "gig-funding/<int:gig_id>/",
        GigFundingPaymentCreateAPIView.as_view(),
        name="gig-funding-payment-create",
    ),

    # Brand payment history
    path(
        "history/",
        PaymentHistoryAPIView.as_view(),
        name="payment-history",
    ),

    # Admin payment monitoring
    path(
        "admin/",
        AdminPaymentListAPIView.as_view(),
        name="admin-payment-list",
    ),

    # SSLCommerz callbacks
    path(
        "callback/success/",
        SSLCommerzSuccessCallbackAPIView.as_view(),
        name="sslcommerz-success",
    ),
    path(
        "callback/fail/",
        SSLCommerzFailCallbackAPIView.as_view(),
        name="sslcommerz-fail",
    ),
    path(
        "callback/cancel/",
        SSLCommerzCancelCallbackAPIView.as_view(),
        name="sslcommerz-cancel",
    ),
    path(
        "callback/ipn/",
        SSLCommerzIPNCallbackAPIView.as_view(),
        name="sslcommerz-ipn",
    ),

    # Brand refund endpoints
    path(
        "refunds/payment/<int:payment_id>/request/",
        BrandRefundRequestAPIView.as_view(),
        name="brand-refund-request",
    ),
    path(
        "refunds/history/",
        BrandRefundHistoryAPIView.as_view(),
        name="brand-refund-history",
    ),

    # Admin refund management
    path(
        "admin/refunds/",
        AdminRefundListAPIView.as_view(),
        name="admin-refund-list",
    ),
    path(
        "admin/refunds/<int:refund_id>/review/",
        AdminRefundReviewAPIView.as_view(),
        name="admin-refund-review",
    ),
    path(
        "admin/refunds/<int:refund_id>/processing/",
        AdminRefundProcessingAPIView.as_view(),
        name="admin-refund-processing",
    ),
    path(
        "admin/refunds/<int:refund_id>/complete/",
        AdminRefundCompletionAPIView.as_view(),
        name="admin-refund-completion",
    ),
    path(
        "admin/refunds/<int:refund_id>/fail/",
        AdminRefundFailureAPIView.as_view(),
        name="admin-refund-failure",
    ),
]
