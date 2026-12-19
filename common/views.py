
from decimal import Decimal

from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsPlatformAdmin

from students.models import StudentProfile, StudentVerification
from brands.models import BrandProfile

from gigs.models import Gig, GigApplication

from payments.models import Payment, Refund
from payouts.models import Payout



class AdminDashboardOverviewAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get(self, request):

        # ==========================================
        # USER STATISTICS
        # ==========================================

        total_users = User.objects.count()

        total_students = User.objects.filter(
            role=User.Role.STUDENT
        ).count()

        total_brands = User.objects.filter(
            role=User.Role.BRAND
        ).count()

        total_admins = User.objects.filter(
            role=User.Role.ADMIN
        ).count()

        total_student_profiles = StudentProfile.objects.count()
        total_brand_profiles = BrandProfile.objects.count()

        # ==========================================
        # STUDENT VERIFICATION STATISTICS
        # ==========================================

        verification_stats = {
            "total": StudentVerification.objects.count(),

            "pending": StudentVerification.objects.filter(
                status="PENDING"
            ).count(),

            "under_review": StudentVerification.objects.filter(
                status="UNDER_REVIEW"
            ).count(),

            "approved": StudentVerification.objects.filter(
                status="APPROVED"
            ).count(),

            "rejected": StudentVerification.objects.filter(
                status="REJECTED"
            ).count(),

            "resubmit_required": StudentVerification.objects.filter(
                status="RESUBMIT_REQUIRED"
            ).count(),
        }

        verification_stats["awaiting_review"] = (
            verification_stats["pending"]
            + verification_stats["under_review"]
        )

        # ==========================================
        # GIG STATISTICS
        # ==========================================

        gig_stats = {
            "total": Gig.objects.count(),

            "draft": Gig.objects.filter(
                status="DRAFT"
            ).count(),

            "submitted": Gig.objects.filter(
                status="SUBMITTED"
            ).count(),

            "under_review": Gig.objects.filter(
                status="UNDER_REVIEW"
            ).count(),

            "approved": Gig.objects.filter(
                status="APPROVED"
            ).count(),

            "published": Gig.objects.filter(
                status="PUBLISHED"
            ).count(),

            "rejected": Gig.objects.filter(
                status="REJECTED"
            ).count(),

            "changes_required": Gig.objects.filter(
                status="CHANGES_REQUIRED"
            ).count(),

            "paused": Gig.objects.filter(
                status="PAUSED"
            ).count(),

            "in_progress": Gig.objects.filter(
                status="IN_PROGRESS"
            ).count(),

            "completed": Gig.objects.filter(
                status="COMPLETED"
            ).count(),

            "closed": Gig.objects.filter(
                status="CLOSED"
            ).count(),
        }

        gig_stats["pending_review"] = (
            gig_stats["submitted"]
            + gig_stats["under_review"]
        )

        total_applications = GigApplication.objects.count()

        # ==========================================
        # PAYMENT STATISTICS
        # ==========================================

        successful_payments = Payment.objects.filter(
            status="SUCCESS"
        )

        successful_payment_total = (
            successful_payments.aggregate(
                total=Sum("amount")
            )["total"] or Decimal("0.00")
        )

        payment_stats = {
            "total": Payment.objects.count(),

            "successful": successful_payments.count(),

            "pending": Payment.objects.filter(
                status="PENDING"
            ).count(),

            "failed": Payment.objects.filter(
                status="FAILED"
            ).count(),

            "cancelled": Payment.objects.filter(
                status="CANCELLED"
            ).count(),

            "refunded": Payment.objects.filter(
                status="REFUNDED"
            ).count(),

            "gross_revenue": successful_payment_total,
        }

        # ==========================================
        # REFUND STATISTICS
        # ==========================================

        refund_stats = {
            "total": Refund.objects.count(),

            "pending": Refund.objects.filter(
                status="PENDING"
            ).count(),

            "approved": Refund.objects.filter(
                status="APPROVED"
            ).count(),

            "processing": Refund.objects.filter(
                status="PROCESSING"
            ).count(),

            "completed": Refund.objects.filter(
                status="COMPLETED"
            ).count(),

            "rejected": Refund.objects.filter(
                status="REJECTED"
            ).count(),

            "failed": Refund.objects.filter(
                status="FAILED"
            ).count(),
        }

        completed_refund_total = (
            Refund.objects.filter(
                status="COMPLETED"
            ).aggregate(
                total=Sum("amount")
            )["total"] or Decimal("0.00")
        )

        net_revenue = (
            successful_payment_total - completed_refund_total
        )

        payment_stats["completed_refunds"] = completed_refund_total
        payment_stats["net_revenue"] = net_revenue

        # ==========================================
        # PAYOUT / WITHDRAWAL STATISTICS
        # ==========================================

        payout_stats = {
            "total": Payout.objects.count(),

            "pending": Payout.objects.filter(
                status="PENDING"
            ).count(),

            "approved": Payout.objects.filter(
                status="APPROVED"
            ).count(),

            "processing": Payout.objects.filter(
                status="PROCESSING"
            ).count(),

            "completed": Payout.objects.filter(
                status="COMPLETED"
            ).count(),

            "failed": Payout.objects.filter(
                status="FAILED"
            ).count(),

            "rejected": Payout.objects.filter(
                status="REJECTED"
            ).count(),
        }

        # ==========================================
        # FINAL RESPONSE
        # ==========================================

        return Response({
            "success": True,
            "message": "Admin dashboard overview retrieved successfully.",

            "data": {
                "users": {
                    "total": total_users,
                    "students": total_students,
                    "brands": total_brands,
                    "admins": total_admins,
                    "student_profiles": total_student_profiles,
                    "brand_profiles": total_brand_profiles,
                },

                "verifications": verification_stats,

                "gigs": gig_stats,

                "applications": {
                    "total": total_applications,
                },

                "payments": payment_stats,

                "refunds": refund_stats,

                "payouts": payout_stats,
            },
        })
