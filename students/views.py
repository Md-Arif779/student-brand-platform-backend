from django.shortcuts import render
from rest_framework.parsers import MultiPartParser, FormParser

# Create your views here.
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction

from accounts.permissions import IsPlatformAdmin
from .permissions import IsStudent, IsVerifiedStudent


from .models import (
    StudentProfile,
    University,
    StudentVerification,
    StudentEducation,
    Department,
    Interest,
    StudentSocialProfile,
    ProfileMedia,
)
from .serializers import (
    StudentProfileSerializer,
    StudentVerificationSerializer,
    UniversitySerializer,
    DepartmentSerializer,
    InterestSerializer,
    StudentSkillsInterestsSerializer,
    PortfolioItemSerializer,
    StudentSocialProfileSerializer,
    StudentSocialProfileSerializer,
    ProfileMediaSerializer,
    StudentEducationSerializer,
    AdminStudentVerificationSerializer,
    AdminStudentVerificationReviewSerializer,
    
)
from .services import (
    StudentProfileService,
    StudentVerificationService,
    StudentSkillsInterestsService,
    StudentPortfolioService,
    StudentSocialProfileService,
    StudentEducationService,
    StudentProfileMediaService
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

class DepartmentListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, university_id):
        departments = Department.objects.filter(
            university_id=university_id,
            university__is_active=True,
            is_active=True
        ).order_by("name")

        serializer = DepartmentSerializer(
            departments,
            many=True
        )

        return Response(serializer.data)


class StudentEducationListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        try:
            student = request.user.student_profile
        except StudentProfile.DoesNotExist:
            return Response(
                {"detail": "Please create your student profile first."},
                status=status.HTTP_400_BAD_REQUEST
            )

        educations = StudentEducationService.get_educations(student)

        serializer = StudentEducationSerializer(
            educations,
            many=True
        )

        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        try:
            student = request.user.student_profile
        except StudentProfile.DoesNotExist:
            return Response(
                {"detail": "Please create your student profile first."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = StudentEducationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        education = StudentEducationService.create_education(
            student,
            serializer.validated_data
        )

        response_serializer = StudentEducationSerializer(education)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )



class StudentEducationDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get_student(self, request):
        try:
            return request.user.student_profile
        except StudentProfile.DoesNotExist:
            return None

    def get_education(self, student, education_id):
        return StudentEducationService.get_education(
            student,
            education_id
        )

    # GET: Retrieve a single education record
    def get(self, request, education_id):
        student = self.get_student(request)

        if not student:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        education = self.get_education(student, education_id)

        if not education:
            return Response(
                {"detail": "Education record not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = StudentEducationSerializer(education)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # PUT: Complete update
    def put(self, request, education_id):
        student = self.get_student(request)

        if not student:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        education = self.get_education(student, education_id)

        if not education:
            return Response(
                {"detail": "Education record not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = StudentEducationSerializer(
            education,
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        updated_education = StudentEducationService.update_education(
            student,
            education_id,
            serializer.validated_data
        )

        response_serializer = StudentEducationSerializer(
            updated_education
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK
        )

    # PATCH: Partial update
    def patch(self, request, education_id):
        student = self.get_student(request)

        if not student:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        education = self.get_education(student, education_id)

        if not education:
            return Response(
                {"detail": "Education record not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = StudentEducationSerializer(
            education,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)

        updated_education = StudentEducationService.update_education(
            student,
            education_id,
            serializer.validated_data
        )

        response_serializer = StudentEducationSerializer(
            updated_education
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK
        )

    # DELETE: Delete education record
    def delete(self, request, education_id):
        student = self.get_student(request)

        if not student:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        education = self.get_education(student, education_id)

        if not education:
            return Response(
                {"detail": "Education record not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        StudentEducationService.delete_education(
            student,
            education_id
        )

        return Response(
            {"message": "Education deleted successfully."},
            status=status.HTTP_200_OK
        )

# ==========================================
# AVAILABLE STUDENT INTERESTS
# ==========================================

class InterestListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        interests = Interest.objects.filter(
            is_active=True
        )

        serializer = InterestSerializer(
            interests,
            many=True
        )

        return Response({
            "success": True,
            "message": "Interests retrieved successfully.",
            "data": serializer.data
        })

# ==========================================
# STUDENT SKILLS & INTERESTS
# ==========================================

class StudentSkillsInterestsAPIView(APIView):
    permission_classes = [
        IsAuthenticated,
        IsStudent,
        IsVerifiedStudent,
    ]

    def get_student(self, request):
        try:
            return request.user.student_profile
        except StudentProfile.DoesNotExist:
            return None

    def get(self, request):
        student = self.get_student(request)

        if not student:
            return Response({
                "success": False,
                "message": "Student profile not found."
            }, status=404)

        serializer = StudentSkillsInterestsSerializer(
            StudentSkillsInterestsService.get_skills_interests(
                student
            )
        )

        return Response({
            "success": True,
            "message": "Skills and interests retrieved successfully.",
            "data": serializer.data
        })

    def put(self, request):
        student = self.get_student(request)

        if not student:
            return Response({
                "success": False,
                "message": "Student profile not found."
            }, status=404)

        serializer = StudentSkillsInterestsSerializer(
            student,
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        updated_student = (
            StudentSkillsInterestsService.update_skills_interests(
                student,
                serializer.validated_data
            )
        )

        response_serializer = StudentSkillsInterestsSerializer(
            updated_student
        )

        return Response({
            "success": True,
            "message": "Skills and interests updated successfully.",
            "data": response_serializer.data
        })

# ==========================================
# STUDENT PORTFOLIO API
# ==========================================

class StudentPortfolioListCreateAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsStudent,
        IsVerifiedStudent,
    ]

    def get_student(self, request):
        try:
            return request.user.student_profile
        except StudentProfile.DoesNotExist:
            return None

    def get(self, request):
        student = self.get_student(request)

        if not student:
            return Response({
                "success": False,
                "message": "Student profile not found."
            }, status=status.HTTP_404_NOT_FOUND)

        portfolio_items = StudentPortfolioService.get_portfolio_items(
            student
        )

        serializer = PortfolioItemSerializer(
            portfolio_items,
            many=True,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "Portfolio items retrieved successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request):
        student = self.get_student(request)

        if not student:
            return Response({
                "success": False,
                "message": "Student profile not found."
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = PortfolioItemSerializer(
            data=request.data,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        portfolio_item = StudentPortfolioService.create_portfolio_item(
            student,
            serializer.validated_data
        )

        response_serializer = PortfolioItemSerializer(
            portfolio_item,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "Portfolio item created successfully.",
            "data": response_serializer.data
        }, status=status.HTTP_201_CREATED)


class StudentPortfolioDetailAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsStudent,
        IsVerifiedStudent,
    ]

    def get_student(self, request):
        try:
            return request.user.student_profile
        except StudentProfile.DoesNotExist:
            return None

    def get_portfolio_item(self, student, item_id):
        return StudentPortfolioService.get_portfolio_item(
            student,
            item_id
        )

    def get(self, request, item_id):
        student = self.get_student(request)

        if not student:
            return Response({
                "success": False,
                "message": "Student profile not found."
            }, status=status.HTTP_404_NOT_FOUND)

        item = self.get_portfolio_item(student, item_id)

        if not item:
            return Response({
                "success": False,
                "message": "Portfolio item not found."
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = PortfolioItemSerializer(
            item,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "Portfolio item retrieved successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, item_id):
        return self.update_item(request, item_id, partial=False)

    def patch(self, request, item_id):
        return self.update_item(request, item_id, partial=True)

    def update_item(self, request, item_id, partial):
        student = self.get_student(request)

        if not student:
            return Response({
                "success": False,
                "message": "Student profile not found."
            }, status=status.HTTP_404_NOT_FOUND)

        item = self.get_portfolio_item(student, item_id)

        if not item:
            return Response({
                "success": False,
                "message": "Portfolio item not found."
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = PortfolioItemSerializer(
            item,
            data=request.data,
            partial=partial,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        updated_item = StudentPortfolioService.update_portfolio_item(
            item,
            serializer.validated_data
        )

        response_serializer = PortfolioItemSerializer(
            updated_item,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "Portfolio item updated successfully.",
            "data": response_serializer.data
        }, status=status.HTTP_200_OK)

    def delete(self, request, item_id):
        student = self.get_student(request)

        if not student:
            return Response({
                "success": False,
                "message": "Student profile not found."
            }, status=status.HTTP_404_NOT_FOUND)

        item = self.get_portfolio_item(student, item_id)

        if not item:
            return Response({
                "success": False,
                "message": "Portfolio item not found."
            }, status=status.HTTP_404_NOT_FOUND)

        StudentPortfolioService.delete_portfolio_item(item)

        return Response({
            "success": True,
            "message": "Portfolio item deleted successfully."
        }, status=status.HTTP_200_OK)


# ==========================================
# STUDENT SOCIAL PROFILE API
# ==========================================

class StudentSocialProfileListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsStudent, IsVerifiedStudent]

    # --------------------------------------
    # GET: List all social profiles
    # --------------------------------------
    def get(self, request):
        try:
            student = request.user.student_profile
        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        profiles = StudentSocialProfileService.get_social_profiles(
            student
        )

        serializer = StudentSocialProfileSerializer(
            profiles,
            many=True
        )

        return Response({
            "success": True,
            "message": "Social profiles retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    # --------------------------------------
    # POST: Create social profile
    # --------------------------------------
    def post(self, request):
        try:
            student = request.user.student_profile
        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = StudentSocialProfileSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        # Check duplicate platform
        platform = serializer.validated_data["platform"]

        if StudentSocialProfile.objects.filter(
            student=student,
            platform=platform
        ).exists():
            return Response({
                "success": False,
                "message": f"You have already added a {platform} profile.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        profile = StudentSocialProfileService.create_social_profile(
            student,
            serializer.validated_data
        )

        return Response({
            "success": True,
            "message": "Social profile created successfully.",
            "data": StudentSocialProfileSerializer(profile).data,
        }, status=status.HTTP_201_CREATED)


# ==========================================
# STUDENT SOCIAL PROFILE DETAIL API
# ==========================================

class StudentSocialProfileDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsStudent, IsVerifiedStudent]

    # --------------------------------------
    # Get profile belonging to current student
    # --------------------------------------
    def get_profile(self, request, profile_id):
        try:
            student = request.user.student_profile
        except StudentProfile.DoesNotExist:
            return None

        return StudentSocialProfileService.get_social_profile(
            student,
            profile_id
        )

    # --------------------------------------
    # GET: Retrieve single social profile
    # --------------------------------------
    def get(self, request, profile_id):
        profile = self.get_profile(request, profile_id)

        if not profile:
            return Response({
                "success": False,
                "message": "Social profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = StudentSocialProfileSerializer(profile)

        return Response({
            "success": True,
            "message": "Social profile retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    # --------------------------------------
    # PUT: Full update
    # --------------------------------------
    def put(self, request, profile_id):
        return self.update_profile(
            request,
            profile_id,
            partial=False
        )

    # --------------------------------------
    # PATCH: Partial update
    # --------------------------------------
    def patch(self, request, profile_id):
        return self.update_profile(
            request,
            profile_id,
            partial=True
        )

    # --------------------------------------
    # Common update method
    # --------------------------------------
    def update_profile(self, request, profile_id, partial=False):
        profile = self.get_profile(request, profile_id)

        if not profile:
            return Response({
                "success": False,
                "message": "Social profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = StudentSocialProfileSerializer(
            profile,
            data=request.data,
            partial=partial
        )

        serializer.is_valid(raise_exception=True)

        # Check duplicate platform during update
        platform = serializer.validated_data.get(
            "platform",
            profile.platform
        )

        duplicate_exists = StudentSocialProfile.objects.filter(
            student=profile.student,
            platform=platform
        ).exclude(
            id=profile.id
        ).exists()

        if duplicate_exists:
            return Response({
                "success": False,
                "message": f"You have already added a {platform} profile.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        updated_profile = StudentSocialProfileService.update_social_profile(
            profile,
            serializer.validated_data
        )

        return Response({
            "success": True,
            "message": "Social profile updated successfully.",
            "data": StudentSocialProfileSerializer(updated_profile).data,
        }, status=status.HTTP_200_OK)

    # --------------------------------------
    # DELETE: Remove social profile
    # --------------------------------------
    def delete(self, request, profile_id):
        profile = self.get_profile(request, profile_id)

        if not profile:
            return Response({
                "success": False,
                "message": "Social profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        StudentSocialProfileService.delete_social_profile(profile)

        return Response({
            "success": True,
            "message": "Social profile deleted successfully.",
            "data": None,
        }, status=status.HTTP_200_OK)


# ==========================================
# STUDENT PROFILE MEDIA API
# ==========================================

class StudentProfileMediaAPIView(APIView):

    permission_classes = [IsAuthenticated, IsStudent, IsVerifiedStudent]

    parser_classes = [
        MultiPartParser,
        FormParser,
    ]

    # --------------------------------------
    # GET: Retrieve profile media
    # --------------------------------------
    def get(self, request):

        try:
            student = request.user.student_profile

        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        profile_media = StudentProfileMediaService.get_profile_media(
            student
        )

        if not profile_media:
            return Response({
                "success": False,
                "message": "Profile media not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = ProfileMediaSerializer(profile_media)

        return Response({
            "success": True,
            "message": "Profile media retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    # --------------------------------------
    # POST: Upload or replace introduction video
    # --------------------------------------
    def post(self, request):

        try:
            student = request.user.student_profile

        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        existing_media = StudentProfileMediaService.get_profile_media(
            student
        )

        # A new media record requires a video
        if (
            not existing_media
            and not request.FILES.get("introduction_video")
        ):
            return Response({
                "success": False,
                "message": "Introduction video is required.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = ProfileMediaSerializer(
            instance=existing_media,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)

        profile_media, created = (
            StudentProfileMediaService.create_or_update_profile_media(
                student,
                serializer.validated_data
            )
        )

        response_serializer = ProfileMediaSerializer(profile_media)

        return Response({
            "success": True,
            "message": (
                "Introduction video uploaded successfully."
                if created
                else "Introduction video updated successfully."
            ),
            "data": response_serializer.data,
        }, status=(
            status.HTTP_201_CREATED
            if created
            else status.HTTP_200_OK
        ))

    # --------------------------------------
    # PUT: Replace introduction video
    # --------------------------------------
    def put(self, request):

        return self.update_profile_media(request)

    # --------------------------------------
    # PATCH: Partial update
    # --------------------------------------
    def patch(self, request):

        return self.update_profile_media(request)

    # --------------------------------------
    # Common update method
    # --------------------------------------
    def update_profile_media(self, request):

        try:
            student = request.user.student_profile

        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        existing_media = StudentProfileMediaService.get_profile_media(
            student
        )

        if not existing_media:
            return Response({
                "success": False,
                "message": "Profile media not found. Upload a video first.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = ProfileMediaSerializer(
            instance=existing_media,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)

        updated_media, created = (
            StudentProfileMediaService.create_or_update_profile_media(
                student,
                serializer.validated_data
            )
        )

        return Response({
            "success": True,
            "message": "Profile media updated successfully.",
            "data": ProfileMediaSerializer(updated_media).data,
        }, status=status.HTTP_200_OK)

    # --------------------------------------
    # DELETE: Remove profile media
    # --------------------------------------
    def delete(self, request):

        try:
            student = request.user.student_profile

        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        profile_media = StudentProfileMediaService.get_profile_media(
            student
        )

        if not profile_media:
            return Response({
                "success": False,
                "message": "Profile media not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        StudentProfileMediaService.delete_profile_media(
            profile_media
        )

        return Response({
            "success": True,
            "message": "Profile media deleted successfully.",
            "data": None,
        }, status=status.HTTP_200_OK)

# ==========================================
# ADMIN STUDENT VERIFICATION LIST API
# ==========================================

class AdminStudentVerificationListAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPlatformAdmin,
    ]

    def get(self, request):

        queryset = StudentVerification.objects.select_related(
            "student",
            "student__user",
            "university",
            "reviewed_by",
        ).exclude(
            status=StudentVerification.Status.NOT_SUBMITTED
        )

        # Status filter
        status_filter = request.query_params.get("status")

        valid_statuses = [
            choice[0]
            for choice in StudentVerification.Status.choices
            if choice[0] != "NOT_SUBMITTED"
        ]

        if status_filter and status_filter.upper() in valid_statuses:
            queryset = queryset.filter(
                status=status_filter.upper()
            )

        # Search filter
        search = request.query_params.get("search", "").strip()

        if search:
            queryset = queryset.filter(
                models.Q(student__full_name__icontains=search)
                | models.Q(student__user__email__icontains=search)
                | models.Q(student__user__phone__icontains=search)
                | models.Q(university__name__icontains=search)
                | models.Q(university_student_id__icontains=search)
                | models.Q(department__icontains=search)
            )

        serializer = AdminStudentVerificationSerializer(
            queryset,
            many=True,
            context={"request": request}
        )

        status_counts = {}

        for status_value, status_label in StudentVerification.Status.choices:
            if status_value == "NOT_SUBMITTED":
                continue

            status_counts[status_value.lower()] = queryset.model.objects.filter(
                status=status_value
            ).count()

        return Response({
            "success": True,
            "message": "Student verification applications retrieved successfully.",
            "count": queryset.count(),
            "status_counts": status_counts,
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


# ==========================================
# ADMIN STUDENT VERIFICATION DETAIL API
# ==========================================

class AdminStudentVerificationDetailAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPlatformAdmin,
    ]

    def get(self, request, verification_id):

        verification = get_object_or_404(
            StudentVerification.objects.select_related(
                "student",
                "student__user",
                "university",
                "reviewed_by",
            ),
            pk=verification_id
        )

        serializer = AdminStudentVerificationSerializer(
            verification,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "Student verification details retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


# ==========================================
# ADMIN STUDENT VERIFICATION REVIEW API
# ==========================================

class AdminStudentVerificationReviewAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPlatformAdmin,
    ]

    def post(self, request, verification_id):

        serializer = AdminStudentVerificationReviewSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        decision = serializer.validated_data["decision"]
        review_note = serializer.validated_data["review_note"]

        with transaction.atomic():

            verification = get_object_or_404(
                StudentVerification.objects.select_for_update(),
                pk=verification_id
            )

            # Do not review an unsubmitted application
            if verification.status == StudentVerification.Status.NOT_SUBMITTED:
                return Response({
                    "success": False,
                    "message": "This verification application has not been submitted.",
                }, status=status.HTTP_400_BAD_REQUEST)

            # Map admin decisions to model statuses
            if decision == "UNDER_REVIEW":
                verification.status = StudentVerification.Status.UNDER_REVIEW
                verification.rejection_reason = ""

            elif decision == "APPROVE":
                verification.status = StudentVerification.Status.APPROVED
                verification.rejection_reason = ""

            elif decision == "REJECT":
                verification.status = StudentVerification.Status.REJECTED
                verification.rejection_reason = review_note

            elif decision == "RESUBMIT_REQUIRED":
                verification.status = StudentVerification.Status.RESUBMIT_REQUIRED
                verification.rejection_reason = review_note

            verification.reviewed_by = request.user
            verification.reviewed_at = timezone.now()

            verification.save(
                update_fields=[
                    "status",
                    "rejection_reason",
                    "reviewed_by",
                    "reviewed_at",
                    "updated_at",
                ]
            )

        response_serializer = AdminStudentVerificationSerializer(
            verification,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "Student verification reviewed successfully.",
            "data": response_serializer.data,
        }, status=status.HTTP_200_OK)
