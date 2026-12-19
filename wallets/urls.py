
from django.urls import path

from .views import (
    StudentWalletAPIView,
    StudentWalletTransactionAPIView,
    StudentWithdrawalRequestAPIView,
    AdminWalletListAPIView,
    AdminWalletDetailAPIView,
    AdminWalletTransactionAPIView,
    AdminWalletAdjustmentAPIView,
    AdminWithdrawalRequestListAPIView,
    AdminWithdrawalReviewAPIView,
)

urlpatterns = [
    # Student Wallet
    path(
        "",
        StudentWalletAPIView.as_view(),
        name="student-wallet",
    ),
    path(
        "transactions/",
        StudentWalletTransactionAPIView.as_view(),
        name="student-wallet-transactions",
    ),

    # Student Withdrawal
    path(
        "withdrawals/",
        StudentWithdrawalRequestAPIView.as_view(),
        name="student-withdrawal-requests",
    ),

    # Admin Wallet
    path(
        "admin/",
        AdminWalletListAPIView.as_view(),
        name="admin-wallet-list",
    ),
    path(
        "admin/students/<int:student_id>/",
        AdminWalletDetailAPIView.as_view(),
        name="admin-wallet-detail",
    ),
    path(
        "admin/students/<int:student_id>/transactions/",
        AdminWalletTransactionAPIView.as_view(),
        name="admin-wallet-transactions",
    ),
    path(
        "admin/adjustment/",
        AdminWalletAdjustmentAPIView.as_view(),
        name="admin-wallet-adjustment",
    ),

    # Admin Withdrawal
    path(
        "admin/withdrawals/",
        AdminWithdrawalRequestListAPIView.as_view(),
        name="admin-withdrawal-list",
    ),
    path(
        "admin/withdrawals/<int:withdrawal_id>/review/",
        AdminWithdrawalReviewAPIView.as_view(),
        name="admin-withdrawal-review",
    ),
]
