
from django.shortcuts import get_object_or_404
from django.db.models import Q

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from brands.models import BrandProfile
from students.models import StudentProfile

from .models import Contract
from .serializers import ContractSerializer


class ContractListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        contracts = Contract.objects.select_related(
            "gig",
            "application",
            "brand",
            "student",
        )

        # Admin can view all contracts.
        if user.is_superuser or user.role == "ADMIN":
            pass

        # Brand can view only its own contracts.
        elif user.role == "BRAND":
            brand = BrandProfile.objects.filter(user=user).first()

            if not brand:
                return Response({
                    "success": False,
                    "message": "Brand profile not found.",
                    "data": None,
                }, status=status.HTTP_404_NOT_FOUND)

            contracts = contracts.filter(brand=brand)

        # Student can view only their own contracts.
        elif user.role == "STUDENT":
            student = StudentProfile.objects.filter(user=user).first()

            if not student:
                return Response({
                    "success": False,
                    "message": "Student profile not found.",
                    "data": None,
                }, status=status.HTTP_404_NOT_FOUND)

            contracts = contracts.filter(student=student)

        else:
            return Response({
                "success": False,
                "message": "You do not have permission to view contracts.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        # Status filter
        status_filter = request.query_params.get("status", "").strip()

        if status_filter and status_filter.upper() != "ALL":
            contracts = contracts.filter(
                status=status_filter.upper()
            )

        # Search filter
        search = request.query_params.get("search", "").strip()

        if search:
            contracts = contracts.filter(
                Q(contract_number__icontains=search)
                | Q(title__icontains=search)
                | Q(gig__title__icontains=search)
                | Q(brand__company_name__icontains=search)
                | Q(student__full_name__icontains=search)
            )

        # Latest contracts first
        contracts = contracts.order_by("-created_at")

        serializer = ContractSerializer(
            contracts,
            many=True
        )

        return Response({
            "success": True,
            "message": "Contracts retrieved successfully.",
            "count": contracts.count(),
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class ContractDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user

        contracts = Contract.objects.select_related(
            "gig",
            "application",
            "brand",
            "student",
        )

        # Admin can view all contracts.
        if user.is_superuser or user.role == "ADMIN":
            pass

        # Brand can view only its own contracts.
        elif user.role == "BRAND":
            brand = BrandProfile.objects.filter(user=user).first()

            if not brand:
                return Response({
                    "success": False,
                    "message": "Brand profile not found.",
                    "data": None,
                }, status=status.HTTP_404_NOT_FOUND)

            contracts = contracts.filter(brand=brand)

        # Student can view only their own contracts.
        elif user.role == "STUDENT":
            student = StudentProfile.objects.filter(user=user).first()

            if not student:
                return Response({
                    "success": False,
                    "message": "Student profile not found.",
                    "data": None,
                }, status=status.HTTP_404_NOT_FOUND)

            contracts = contracts.filter(student=student)

        else:
            return Response({
                "success": False,
                "message": "You do not have permission to view this contract.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        contract = get_object_or_404(
            contracts,
            pk=pk
        )

        serializer = ContractSerializer(contract)

        return Response({
            "success": True,
            "message": "Contract retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)
