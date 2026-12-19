
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q
from django.db.models import Q, Count
from accounts.permissions import IsPlatformAdmin
from .models import Subscription
from brands.models import BrandProfile

from .serializers import PackageSerializer, SubscriptionSerializer
from .services import PackageService, SubscriptionService


# ==========================================
# PACKAGE LIST & CREATE API
# ==========================================


class PackageListCreateAPIView(APIView):

    permission_classes = [AllowAny]

    def get(self, request):

        # Admin can view all packages
        is_admin = (
            request.user.is_authenticated
            and (
                request.user.is_superuser
                or getattr(request.user, "role", None) == "ADMIN"
            )
        )

        if is_admin:
            packages = PackageService.get_all_packages()

            # Active / Inactive filter
            package_status = request.query_params.get(
                "status", "ALL"
            ).strip().upper()

            if package_status == "ACTIVE":
                packages = packages.filter(is_active=True)

            elif package_status == "INACTIVE":
                packages = packages.filter(is_active=False)

            # Search by package name or description
            search = request.query_params.get(
                "search", ""
            ).strip()

            if search:
                packages = packages.filter(
                    Q(name__icontains=search)
                    | Q(description__icontains=search)
                )

        else:
            # Public and Brand users can only see active packages
            packages = PackageService.get_active_packages()

        serializer = PackageSerializer(
            packages,
            many=True,
        )

        return Response({
            "success": True,
            "message": "Packages retrieved successfully.",
            "count": packages.count(),
            "data": serializer.data,
        })

    def post(self, request):

        if (
            not request.user.is_authenticated
            or getattr(request.user, "role", None) != "ADMIN"
        ):
            return Response({
                "success": False,
                "message": "Only administrators can create packages.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = PackageSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        package = PackageService.create_package(
            serializer.validated_data
        )

        return Response({
            "success": True,
            "message": "Package created successfully.",
            "data": PackageSerializer(package).data,
        }, status=status.HTTP_201_CREATED)



# ==========================================
# PACKAGE DETAIL / UPDATE / DEACTIVATE API
# ==========================================

class PackageDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def check_admin(self, request):

        return getattr(request.user, "role", None) == "ADMIN"

    def get_package(self, package_id):

        return PackageService.get_package_for_admin(
            package_id
        )

    def get(self, request, package_id):

        if not self.check_admin(request):
            return Response({
                "success": False,
                "message": "Only administrators can access this package.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        package = self.get_package(package_id)

        if not package:
            return Response({
                "success": False,
                "message": "Package not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        return Response({
            "success": True,
            "message": "Package retrieved successfully.",
            "data": PackageSerializer(package).data,
        })

    def put(self, request, package_id):

        return self.update_package(request, package_id)

    def patch(self, request, package_id):

        return self.update_package(request, package_id)

    def update_package(self, request, package_id):

        if not self.check_admin(request):
            return Response({
                "success": False,
                "message": "Only administrators can update packages.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        package = self.get_package(package_id)

        if not package:
            return Response({
                "success": False,
                "message": "Package not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = PackageSerializer(
            package,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        package = PackageService.update_package(
            package,
            serializer.validated_data,
        )

        return Response({
            "success": True,
            "message": "Package updated successfully.",
            "data": PackageSerializer(package).data,
        })

    def delete(self, request, package_id):

        if not self.check_admin(request):
            return Response({
                "success": False,
                "message": "Only administrators can deactivate packages.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        package = self.get_package(package_id)

        if not package:
            return Response({
                "success": False,
                "message": "Package not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        package = PackageService.update_package(
            package,
            {"is_active": False},
        )

        return Response({
            "success": True,
            "message": "Package deactivated successfully.",
            "data": PackageSerializer(package).data,
        })


# ==========================================
# BRAND SUBSCRIPTION LIST & CREATE API
# ==========================================

class BrandSubscriptionListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def check_brand(self, request):

        return getattr(request.user, "role", None) == "BRAND"

    def get_brand(self, request):

        return request.user.brand_profile

    def get(self, request):

        if not self.check_brand(request):
            return Response({
                "success": False,
                "message": "Only brands can access subscriptions.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            brand = self.get_brand(request)

        except BrandProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        subscriptions = SubscriptionService.get_brand_subscriptions(
            brand
        )

        serializer = SubscriptionSerializer(
            subscriptions,
            many=True,
        )

        return Response({
            "success": True,
            "message": "Subscriptions retrieved successfully.",
            "data": serializer.data,
        })

    def post(self, request):

        if not self.check_brand(request):
            return Response({
                "success": False,
                "message": "Only brands can purchase packages.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            brand = self.get_brand(request)

        except BrandProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = SubscriptionSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        package = serializer.validated_data["package"]

        # Check package availability

        if not package.is_active:
            return Response({
                "success": False,
                "message": "This package is not available.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        # Prevent duplicate pending or active subscriptions

        if SubscriptionService.has_pending_or_active_subscription(
            brand
        ):
            return Response({
                "success": False,
                "message": "You already have a pending or active subscription.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        # Create pending subscription

        subscription = SubscriptionService.create_subscription(
            brand=brand,
            package=package,
        )

        return Response({
            "success": True,
            "message": "Subscription request created. Complete payment to activate it.",
            "data": SubscriptionSerializer(subscription).data,
        }, status=status.HTTP_201_CREATED)


# ==========================================
# ADMIN SUBSCRIPTION LIST API
# ==========================================

class AdminSubscriptionListAPIView(APIView):

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):

        subscriptions = (
            Subscription.objects
            .select_related(
                "brand",
                "brand__user",
                "package",
            )
            .all()
            .order_by("-created_at")
        )

        # Global status counts
        status_counts = {
            item["status"]: item["total"]
            for item in Subscription.objects.values(
                "status"
            ).annotate(total=Count("id"))
        }

        # Status filter
        status_filter = request.query_params.get(
            "status", "ALL"
        ).strip().upper()

        if status_filter != "ALL":
            subscriptions = subscriptions.filter(
                status=status_filter
            )

        # Search filter
        search = request.query_params.get(
            "search", ""
        ).strip()

        if search:
            subscriptions = subscriptions.filter(
                Q(brand__company_name__icontains=search)
                | Q(brand__user__email__icontains=search)
                | Q(package__name__icontains=search)
            )

        serializer = SubscriptionSerializer(
            subscriptions,
            many=True,
        )

        return Response({
            "success": True,
            "message": "All subscriptions retrieved successfully.",
            "count": subscriptions.count(),
            "status_counts": {
                "total": sum(status_counts.values()),
                "pending": status_counts.get("PENDING", 0),
                "active": status_counts.get("ACTIVE", 0),
                "expired": status_counts.get("EXPIRED", 0),
                "cancelled": status_counts.get("CANCELLED", 0),
            },
            "data": serializer.data,
        }, status=status.HTTP_200_OK)
