
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import JSONParser, FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import BrandProfileSerializer
from .services import BrandProfileService


class BrandProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def check_brand_role(self, request):
        return getattr(request.user, "role", None) == "BRAND"

    def get(self, request):
        if not self.check_brand_role(request):
            return Response(
                {"detail": "Only brand accounts can access this profile."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile = BrandProfileService.get_profile(request.user)

        if not profile:
            return Response(
                {"detail": "Brand profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(BrandProfileSerializer(profile).data)

    def post(self, request):
        if not self.check_brand_role(request):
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
        return self.update_profile(request)

    def patch(self, request):
        return self.update_profile(request)

    def update_profile(self, request):
        if not self.check_brand_role(request):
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






