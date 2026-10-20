from django.shortcuts import render

# Create your views here.
from rest_framework.permissions import IsAdminUser


from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import JSONParser, FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BrandProfile
from .serializers import BrandProfileSerializer, BrandVerificationReviewSerializer
from .services import BrandProfileService


class BrandProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        profile = BrandProfileService.get_profile(request.user)

        if not profile:
            return Response(
                {"detail": "Brand profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(BrandProfileSerializer(profile).data)

    def post(self, request):
        if getattr(request.user, "role", None) != "BRAND":
            return Response(
                {"detail": "Only brand accounts can create a brand profile."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = BrandProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            profile = BrandProfileService.create_profile(
                request.user,
                serializer.validated_data,
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            BrandProfileSerializer(profile).data,
            status=status.HTTP_201_CREATED,
        )

    def put(self, request):
        if getattr(request.user, "role", None) != "BRAND":
            return Response(
                {"detail": "Only brand accounts can update a brand profile."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile = BrandProfileService.get_profile(request.user)

        if not profile:
            return Response(
                {"detail": "Create your brand profile first."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = BrandProfileSerializer(
            profile,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        profile = BrandProfileService.update_profile(
            profile,
            serializer.validated_data,
        )

        return Response(BrandProfileSerializer(profile).data)



class BrandVerificationAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if getattr(request.user, "role", None) != "BRAND":
            return Response(
                {"detail": "Only brand accounts can submit verification."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile = BrandProfileService.get_profile(request.user)

        if not profile:
            return Response(
                {"detail": "Create your brand profile first."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            profile = BrandProfileService.submit_verification(profile)
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            BrandProfileSerializer(profile).data,
            status=status.HTTP_200_OK,
        )


class AdminBrandVerificationReviewAPIView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            profile = BrandProfile.objects.get(pk=pk)
        except BrandProfile.DoesNotExist:
            return Response(
                {"detail": "Brand profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = BrandVerificationReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            profile = BrandProfileService.review_verification(
                profile=profile,
                reviewer=request.user,
                decision=serializer.validated_data["decision"],
                rejection_reason=serializer.validated_data.get(
                    "rejection_reason", ""
                ),
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(BrandProfileSerializer(profile).data)




class AdminBrandVerificationListAPIView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        profiles = BrandProfile.objects.filter(
            verification_status__in=[
                BrandProfile.VerificationStatus.PENDING,
                BrandProfile.VerificationStatus.UNDER_REVIEW,
            ]
        ).order_by("submitted_at")

        serializer = BrandProfileSerializer(
            profiles,
            many=True,
        )

        return Response(serializer.data)


