from django.shortcuts import render

# Create your views here.

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import WorkSubmission
from .serializers import (
    WorkSubmissionSerializer,
    WorkSubmissionCreateSerializer,
    SubmissionAttachmentCreateSerializer,
)
from .services import WorkSubmissionService


class WorkSubmissionCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, contract_id):

        if request.user.role != "STUDENT":
            return Response(
                {
                    "success": False,
                    "message": "Only students can submit work.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = WorkSubmissionCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            validated_files = []

            for uploaded_file in request.FILES.getlist("files"):
                file_serializer = SubmissionAttachmentCreateSerializer(
                    data={
                        "file": uploaded_file,
                        "file_name": uploaded_file.name,
                    }
                )

                file_serializer.is_valid(raise_exception=True)

                validated_files.append(
                    file_serializer.validated_data["file"]
                )

            submission = WorkSubmissionService.create_submission(
                user=request.user,
                contract_id=contract_id,
                description=serializer.validated_data["description"],
                files=validated_files,
            )

        except ValidationError as error:
            return Response(
                {
                    "success": False,
                    "message": error.messages,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        response_serializer = WorkSubmissionSerializer(submission)

        return Response(
            {
                "success": True,
                "message": "Work submitted successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )



class WorkSubmissionListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        # Base queryset
        submissions = WorkSubmission.objects.select_related(
            "contract",
            "contract__brand",
            "contract__student",
            "submitted_by",
            "reviewed_by",
        ).prefetch_related("attachments")

        # ADMIN: All platform submissions
        if (
            request.user.is_superuser
            or request.user.role == "ADMIN"
        ):
            pass

        # STUDENT: Only own submissions
        elif request.user.role == "STUDENT":
            submissions = submissions.filter(
                submitted_by=request.user
            )

        # BRAND: Only submissions for own GIGs
        elif request.user.role == "BRAND":
            submissions = submissions.filter(
                contract__brand__user=request.user
            )

        else:
            return Response(
                {
                    "success": False,
                    "message": "You are not authorized to view submissions.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # Status filter
        status_filter = request.query_params.get(
            "status", ""
        ).strip().upper()

        if status_filter and status_filter != "ALL":
            submissions = submissions.filter(
                status=status_filter
            )

        # Search filter
        search = request.query_params.get(
            "search", ""
        ).strip()

        if search:
            submissions = submissions.filter(
                Q(contract__contract_number__icontains=search)
                | Q(contract__title__icontains=search)
                | Q(contract__gig__title__icontains=search)
                | Q(submitted_by__email__icontains=search)
                | Q(description__icontains=search)
                | Q(review_note__icontains=search)
            )

        submissions = submissions.order_by("-submitted_at")

        serializer = WorkSubmissionSerializer(
            submissions,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Submissions retrieved successfully.",
                "count": submissions.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class WorkSubmissionDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, submission_id):

        submissions = WorkSubmission.objects.select_related(
            "contract",
            "contract__brand",
            "contract__student",
            "submitted_by",
            "reviewed_by",
        ).prefetch_related("attachments")

        # ADMIN: Can view any submission
        if (
            request.user.is_superuser
            or request.user.role == "ADMIN"
        ):
            pass

        # STUDENT: Only own submissions
        elif request.user.role == "STUDENT":
            submissions = submissions.filter(
                submitted_by=request.user
            )

        # BRAND: Only submissions for own GIGs
        elif request.user.role == "BRAND":
            submissions = submissions.filter(
                contract__brand__user=request.user
            )

        else:
            return Response(
                {
                    "success": False,
                    "message": "You are not authorized to view submissions.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        submission = get_object_or_404(
            submissions,
            id=submission_id,
        )

        serializer = WorkSubmissionSerializer(submission)

        return Response(
            {
                "success": True,
                "message": "Submission retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )



class WorkSubmissionReviewAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, submission_id):

        if request.user.role != "BRAND":
            return Response(
                {
                    "success": False,
                    "message": "Only brands can review submissions.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        decision = request.data.get("decision")
        review_note = request.data.get("review_note", "")

        try:
            submission = WorkSubmissionService.review_submission(
                user=request.user,
                submission_id=submission_id,
                decision=decision,
                review_note=review_note,
            )

        except ValidationError as error:
            return Response(
                {
                    "success": False,
                    "message": error.messages,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = WorkSubmissionSerializer(submission)

        return Response(
            {
                "success": True,
                "message": "Submission reviewed successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


