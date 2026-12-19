
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from accounts.permissions import IsPlatformAdmin
from gigs.models import Gig

from .models import CommissionSetting
from .serializers import (
    CommissionSettingSerializer,
    CommissionSettingCreateSerializer,
)


class AdminCommissionSettingAPIView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get(self, request):

        settings = CommissionSetting.objects.select_related(
            "gig",
            "created_by",
        ).all()

        serializer = CommissionSettingSerializer(
            settings,
            many=True,
        )

        return Response({
            "success": True,
            "count": settings.count(),
            "data": serializer.data,
        })

    @transaction.atomic
    def post(self, request):

        serializer = CommissionSettingCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        gig = serializer.validated_data["gig"]

        # Lock the GIG while updating its commission rate.
        gig = Gig.objects.select_for_update().get(
            pk=gig.pk
        )

        # Deactivate the previous active rate for this GIG.
        CommissionSetting.objects.filter(
            gig=gig,
            is_active=True,
        ).update(is_active=False)

        # Create the new active commission rate.
        setting = serializer.save(
            created_by=request.user,
            is_active=True,
        )

        response_serializer = CommissionSettingSerializer(
            setting
        )

        return Response({
            "success": True,
            "message": "GIG commission rate configured successfully.",
            "data": response_serializer.data,
        }, status=status.HTTP_201_CREATED)
