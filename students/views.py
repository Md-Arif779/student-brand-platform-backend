from django.shortcuts import render

# Create your views here.
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsStudent


from .models import University
from .serializers import (
    StudentProfileSerializer,
    StudentVerificationSerializer,
    UniversitySerializer,
)
from .services import (
    StudentProfileService,
    StudentVerificationService,
)


class StudentProfileAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsStudent,
    ]

    parser_classes = [
        JSONParser,
        MultiPartParser,
        FormParser,
    ]

    def get(self, request):
        profile = StudentProfileService.get_profile(
            user=request.user
        )

        if profile is None:
            return Response(
                {
                    "success": True,
                    "message": "Student profile not found.",
                    "data": None,
                },
                status=status.HTTP_200_OK,
            )

        serializer = StudentProfileSerializer(
            profile
        )

        return Response(
            {
                "success": True,
                "message": "Student profile retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        existing_profile = StudentProfileService.get_profile(
            user=request.user
        )

        if existing_profile is not None:
            return Response(
                {
                    "success": False,
                    "message": "Student profile already exists.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = StudentProfileSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        profile = StudentProfileService.create_profile(
            user=request.user,
            full_name=serializer.validated_data[
                "full_name"
            ],
            profile_photo=serializer.validated_data.get(
                "profile_photo"
            ),
            date_of_birth=serializer.validated_data.get(
                "date_of_birth"
            ),
            gender=serializer.validated_data.get(
                "gender",
                "",
            ),
            bio=serializer.validated_data.get(
                "bio",
                "",
            ),
            location=serializer.validated_data.get(
                "location",
                "",
            ),
            skills=serializer.validated_data.get(
                "skills",
                [],
            ),
        )

        response_serializer = StudentProfileSerializer(
            profile
        )

        return Response(
            {
                "success": True,
                "message": "Student profile created successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )

    def put(self, request):
        profile = StudentProfileService.get_profile(
            user=request.user
        )

        if profile is None:
            return Response(
                {
                    "success": False,
                    "message": "Student profile not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = StudentProfileSerializer(
            profile,
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True
        )

        profile = StudentProfileService.update_profile(
            profile=profile,
            full_name=serializer.validated_data[
                "full_name"
            ],
            profile_photo=serializer.validated_data.get(
                "profile_photo"
            ),
            date_of_birth=serializer.validated_data.get(
                "date_of_birth"
            ),
            gender=serializer.validated_data.get(
                "gender",
                "",
            ),
            bio=serializer.validated_data.get(
                "bio",
                "",
            ),
            location=serializer.validated_data.get(
                "location",
                "",
            ),
            skills=serializer.validated_data.get(
                "skills",
                [],
            ),
        )

        response_serializer = StudentProfileSerializer(
            profile
        )

        return Response(
            {
                "success": True,
                "message": "Student profile updated successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_200_OK,
        )



class UniversityListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        universities = University.objects.filter(
            is_active=True
        ).order_by("name")

        serializer = UniversitySerializer(
            universities,
            many=True,
        )

        return Response({
            "success": True,
            "message": "Universities retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class StudentVerificationAPIView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    parser_classes = [
        JSONParser,
        MultiPartParser,
        FormParser,
    ]

    def get(self, request):
        student_profile = StudentProfileService.get_profile(
            user=request.user
        )

        if student_profile is None:
            return Response({
                "success": False,
                "message": "Please complete your student profile first.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        verification = StudentVerificationService.get_verification(
            student_profile=student_profile
        )

        if verification is None:
            return Response({
                "success": True,
                "message": "No verification request found.",
                "data": None,
            }, status=status.HTTP_200_OK)

        serializer = StudentVerificationSerializer(verification)

        return Response({
            "success": True,
            "message": "Verification status retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    def post(self, request):
        student_profile = StudentProfileService.get_profile(
            user=request.user
        )

        if student_profile is None:
            return Response({
                "success": False,
                "message": "Please complete your student profile first.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = StudentVerificationSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            verification = StudentVerificationService.submit_verification(
                student_profile=student_profile,
                university=data["university"],
                department=data["department"],
                university_student_id=data["university_student_id"],
                graduation_year=data["graduation_year"],
                method=data["method"],
                university_email=data.get("university_email", ""),
                document=data.get("document"),
            )
        except ValueError as exc:
            return Response({
                "success": False,
                "message": str(exc),
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        response_serializer = StudentVerificationSerializer(
            verification
        )

        return Response({
            "success": True,
            "message": "Verification request submitted successfully.",
            "data": response_serializer.data,
        }, status=status.HTTP_201_CREATED)
