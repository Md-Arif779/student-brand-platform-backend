from django.db.models import Prefetch, Q
from commissions.models import CommissionSetting
from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from django.db.models import Prefetch
from commissions.models import CommissionSetting
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from brands.models import BrandProfile
from students.models import StudentProfile

from .models import (
    Gig,
    GigCategory,
    GigApplication,
    GigModerationHistory,
)

from .serializers import (
    GigSerializer,
    GigCategorySerializer,
    GigModerationHistorySerializer,
    GigApplicationSerializer,
    BrandGigApplicantSerializer,
    GigDeliverableSerializer,
)

from .services import (
    GigCategoryService,
    GigService,
    GigApplicationService,
    AdminGigHiringService,
    AdminGigDeliverablesService,
)


def service_error_response(error):
    return Response({
        "success": False,
        "message": str(error),
        "data": None,
    }, status=status.HTTP_400_BAD_REQUEST)


def get_brand_profile(user):
    try:
        return user.brand_profile
    except BrandProfile.DoesNotExist:
        return None


def is_admin_user(user):
    return user.is_authenticated and (
        user.is_superuser or user.role == "ADMIN"
    )


class GigCategoryListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        categories = GigCategoryService.get_active_categories()
        serializer = GigCategorySerializer(categories, many=True)

        return Response({
            "success": True,
            "message": "GIG categories retrieved successfully.",
            "data": serializer.data,
        })


class BrandGigListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != "BRAND":
            return Response({
                "success": False,
                "message": "Only brands can access this endpoint.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        brand = get_brand_profile(request.user)

        if not brand:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        gigs = GigService.get_brand_gigs(brand)
        serializer = GigSerializer(gigs, many=True)

        return Response({
            "success": True,
            "message": "Your GIGs retrieved successfully.",
            "data": serializer.data,
        })

    def post(self, request):
        if request.user.role != "BRAND":
            return Response({
                "success": False,
                "message": "Only brands can create GIGs.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        brand = get_brand_profile(request.user)

        if not brand:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = GigSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                "success": False,
                "message": "Validation failed.",
                "data": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            gig = GigService.create_gig(
                brand=brand,
                validated_data=serializer.validated_data,
            )
        except DjangoValidationError as error:
            return service_error_response(error)

        response_serializer = GigSerializer(gig)

        return Response({
            "success": True,
            "message": "GIG created successfully.",
            "data": response_serializer.data,
        }, status=status.HTTP_201_CREATED)


class BrandGigDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_brand_gig(self, request, pk):
        if request.user.role != "BRAND":
            return None

        brand = get_brand_profile(request.user)

        if not brand:
            return None

        return get_object_or_404(
            Gig,
            pk=pk,
            brand=brand,
        )

    def get(self, request, pk):
        gig = self.get_brand_gig(request, pk)

        if gig is None:
            return Response({
                "success": False,
                "message": "GIG not found or access denied.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = GigSerializer(gig)

        return Response({
            "success": True,
            "message": "GIG retrieved successfully.",
            "data": serializer.data,
        })

    def put(self, request, pk):
        return self.update_gig(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update_gig(request, pk, partial=True)

    def update_gig(self, request, pk, partial):
        gig = self.get_brand_gig(request, pk)

        if gig is None:
            return Response({
                "success": False,
                "message": "GIG not found or access denied.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = GigSerializer(
            gig,
            data=request.data,
            partial=partial,
        )

        if not serializer.is_valid():
            return Response({
                "success": False,
                "message": "Validation failed.",
                "data": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            updated_gig = GigService.update_gig(
                gig,
                serializer.validated_data,
            )
        except DjangoValidationError as error:
            return service_error_response(error)

        response_serializer = GigSerializer(updated_gig)

        return Response({
            "success": True,
            "message": "GIG updated successfully.",
            "data": response_serializer.data,
        })


class BrandGigSubmitAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        if request.user.role != "BRAND":
            return Response({
                "success": False,
                "message": "Only brands can submit GIGs.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        brand = get_brand_profile(request.user)

        if not brand:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        gig = get_object_or_404(
            Gig,
            pk=pk,
            brand=brand,
        )

        try:
            submitted_gig = GigService.submit_for_review(
                gig=gig,
                performed_by=request.user,
            )
        except DjangoValidationError as error:
            return service_error_response(error)

        serializer = GigSerializer(submitted_gig)

        return Response({
            "success": True,
            "message": "GIG submitted for review successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class AdminGigModerationAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, action):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only administrators can moderate GIGs.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        gig = get_object_or_404(Gig, pk=pk)

        note = request.data.get("note", "")

        moderation_actions = {
            "start-review": lambda: GigService.start_review(
                gig,
                request.user,
            ),
            "approve": lambda: GigService.approve_gig(
                gig,
                request.user,
                note,
            ),
            "reject": lambda: GigService.reject_gig(
                gig,
                request.user,
                note,
            ),
            "request-changes": lambda: GigService.request_changes(
                gig,
                request.user,
                note,
            ),
        }

        moderation_action = moderation_actions.get(action)

        if not moderation_action:
            return Response({
                "success": False,
                "message": "Invalid moderation action.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            updated_gig = moderation_action()
        except DjangoValidationError as error:
            return service_error_response(error)

        serializer = GigSerializer(updated_gig)

        return Response({
            "success": True,
            "message": "GIG moderation action completed successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class AdminGigPublishPauseAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, action):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only administrators can publish or pause GIGs.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        gig = get_object_or_404(Gig, pk=pk)

        try:
            if action == "publish":
                updated_gig = GigService.publish_gig(
                    gig,
                    request.user,
                )

            elif action == "pause":
                updated_gig = GigService.pause_gig(
                    gig,
                    request.user,
                    request.data.get("note", ""),
                )

            else:
                return Response({
                    "success": False,
                    "message": "Invalid action.",
                    "data": None,
                }, status=status.HTTP_400_BAD_REQUEST)

        except DjangoValidationError as error:
            return service_error_response(error)

        serializer = GigSerializer(updated_gig)

        return Response({
            "success": True,
            "message": f"GIG {action} completed successfully.",
            "data": serializer.data,
        })


class AdminGigDeliverablesUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only admins can update GIG deliverables.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        gig = get_object_or_404(Gig, pk=pk)

        deliverables_data = request.data.get("deliverables_list")

        serializer = GigDeliverableSerializer(
            data=deliverables_data,
            many=True,
        )

        if not serializer.is_valid():
            return Response({
                "success": False,
                "message": "Invalid deliverables data.",
                "data": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            updated_gig = AdminGigDeliverablesService.replace_deliverables(
                gig=gig,
                deliverables_data=serializer.validated_data,
            )

        except DjangoValidationError as error:
            return service_error_response(error)

        updated_gig = Gig.objects.prefetch_related(
            "deliverables_list"
        ).get(pk=updated_gig.pk)

        response_serializer = GigSerializer(
            updated_gig,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "GIG deliverables updated successfully.",
            "data": response_serializer.data,
        }, status=status.HTTP_200_OK)


class PublicGigListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):

        gigs = Gig.objects.filter(
            status="PUBLISHED"
        ).select_related(
            "brand",
            "category",
        ).prefetch_related(
            "deliverables_list",
        )

        serializer = GigSerializer(
            gigs,
            many=True,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "Published GIGs retrieved successfully.",
            "data": serializer.data,
        })


class PublicGigDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):

        gig = get_object_or_404(
            Gig.objects.select_related(
                "brand",
                "category",
            ).prefetch_related(
                "deliverables_list",
            ),
            pk=pk,
            status="PUBLISHED",
        )

        serializer = GigSerializer(
            gig,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "GIG details retrieved successfully.",
            "data": serializer.data,
        })


class StudentGigApplicationListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != "STUDENT":
            return Response({
                "success": False,
                "message": "Only students can access their applications.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            student = StudentProfile.objects.get(
                user=request.user
            )
        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        applications = GigApplicationService.get_student_applications(
            student
        )

        serializer = GigApplicationSerializer(
            applications,
            many=True,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "Student applications retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class StudentGigApplyAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, gig_id):

        if request.user.role != "STUDENT":
            return Response({
                "success": False,
                "message": "Only students can apply for GIGs.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        try:
            student = StudentProfile.objects.get(
                user=request.user
            )
        except StudentProfile.DoesNotExist:
            return Response({
                "success": False,
                "message": "Student profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = GigApplicationSerializer(
            data=request.data,
            context={"request": request},
        )

        if not serializer.is_valid():
            return Response({
                "success": False,
                "message": "Application validation failed.",
                "data": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        gig = GigService.get_gig_by_id(gig_id)

        if not gig:
            return Response({
                "success": False,
                "message": "GIG not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        try:
            application = GigApplicationService.apply_for_gig(
                student=student,
                gig=gig,
                cover_letter=serializer.validated_data["cover_letter"],
            )

        except DjangoValidationError as error:
            return service_error_response(error)

        response_serializer = GigApplicationSerializer(
            application,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "GIG application submitted successfully.",
            "data": response_serializer.data,
        }, status=status.HTTP_201_CREATED)


class BrandGigApplicantListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        if request.user.role != "BRAND":
            return Response({
                "success": False,
                "message": "Only brands can view GIG applicants.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        brand = get_brand_profile(request.user)

        if not brand:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        gig = get_object_or_404(
            Gig,
            pk=pk,
            brand=brand,
        )

        applications = (
            GigApplication.objects
            .filter(gig=gig)
            .select_related(
                "gig",
                "student",
                "student__profile_media",
                "student__verification",
                "student__verification__university",
            )
            .prefetch_related(
                "student__educations__university",
                "student__educations__department",
                "student__interests",
                "student__portfolio_items",
                "student__social_profiles",
            )
            .order_by("-applied_at")
        )

        serializer = BrandGigApplicantSerializer(
            applications,
            many=True,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "GIG applicants retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class BrandGigApplicantShortlistAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        if request.user.role != "BRAND":
            return Response({
                "success": False,
                "message": "Only brands can shortlist applicants.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        brand = get_brand_profile(request.user)

        if not brand:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        try:
            application = GigApplicationService.shortlist_application(
                application_id=pk,
                brand=brand,
            )

            serializer = BrandGigApplicantSerializer(
                application,
                context={"request": request},
            )

            return Response({
                "success": True,
                "message": "Applicant shortlisted successfully.",
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        except DjangoValidationError as error:
            return service_error_response(error)


class BrandGigApplicantEligibilityAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        if request.user.role != "BRAND":
            return Response({
                "success": False,
                "message": "Only brands can complete applicant eligibility.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        brand = get_brand_profile(request.user)

        if not brand:
            return Response({
                "success": False,
                "message": "Brand profile not found.",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        brand_note = request.data.get("brand_note", "")

        if not isinstance(brand_note, str):
            return Response({
                "success": False,
                "message": "Brand note must be a string.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            application = GigApplicationService.complete_eligibility(
                application_id=pk,
                brand=brand,
                brand_note=brand_note,
            )

            serializer = BrandGigApplicantSerializer(
                application,
                context={"request": request},
            )

            return Response({
                "success": True,
                "message": "Applicant eligibility completed successfully.",
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        except DjangoValidationError as error:
            return service_error_response(error)


class AdminGigHiringAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only admins can process final hiring decisions.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        decision = request.data.get("decision", "").upper()
        note = request.data.get("note", "")

        if not isinstance(decision, str):
            return Response({
                "success": False,
                "message": "Decision must be a string.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        if not isinstance(note, str):
            return Response({
                "success": False,
                "message": "Note must be a string.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            application = AdminGigHiringService.process_hiring_decision(
                application_id=pk,
                admin_user=request.user,
                decision=decision,
                note=note,
            )

            serializer = BrandGigApplicantSerializer(
                application,
                context={"request": request},
            )

            return Response({
                "success": True,
                "message": (
                    "Applicant hired successfully."
                    if decision == "HIRE"
                    else "Applicant rejected successfully."
                ),
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        except DjangoValidationError as error:
            return service_error_response(error)




class PublicGigListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):

        gigs = Gig.objects.filter(
            status="PUBLISHED",
            commission_settings__is_active=True,
        ).distinct().select_related(
            "brand",
            "category",
        ).prefetch_related(
            "deliverables_list",
            Prefetch(
                "commission_settings",
                queryset=CommissionSetting.objects.filter(
                    is_active=True
                ),
            ),
        )

        serializer = GigSerializer(
            gigs,
            many=True,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "Published GIGs retrieved successfully.",
            "data": serializer.data,
        })


class PublicGigDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):

        gig = get_object_or_404(
            Gig.objects.select_related(
                "brand",
                "category",
            ).prefetch_related(
                "deliverables_list",
                Prefetch(
                    "commission_settings",
                    queryset=CommissionSetting.objects.filter(
                        is_active=True
                    ),
                ),
            ),
            pk=pk,
            status="PUBLISHED",
            commission_settings__is_active=True,
        )

        serializer = GigSerializer(
            gig,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "GIG details retrieved successfully.",
            "data": serializer.data,
        })


class AdminGigListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only administrators can access all GIGs.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        gigs = (
            Gig.objects
            .select_related("brand", "category")
            .prefetch_related("deliverables_list")
            .all()
            .order_by("-created_at")
        )

        # Status filter
        status_filter = request.query_params.get("status")

        if status_filter and status_filter.upper() != "ALL":
            gigs = gigs.filter(status=status_filter.upper())

        # Search filter
        search = request.query_params.get("search", "").strip()

        if search:
            gigs = gigs.filter(
                Q(title__icontains=search)
                | Q(brand__company_name__icontains=search)
                | Q(category__name__icontains=search)
                | Q(id__icontains=search)
            )

        serializer = GigSerializer(
            gigs,
            many=True,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "All GIGs retrieved successfully.",
            "count": gigs.count(),
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class AdminGigDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only administrators can access GIG details.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        gig = get_object_or_404(
            Gig.objects
            .select_related("brand", "category")
            .prefetch_related("deliverables_list"),
            pk=pk,
        )

        serializer = GigSerializer(
            gig,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "GIG details retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class AdminGigModerationHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only administrators can access GIG moderation history.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        history = (
            GigModerationHistory.objects
            .select_related(
                "gig",
                "gig__brand",
                "performed_by",
            )
            .all()
            .order_by("-created_at")
        )

        action_filter = request.query_params.get("action", "").strip()

        if action_filter and action_filter.upper() != "ALL":
            history = history.filter(action=action_filter.upper())

        gig_id = request.query_params.get("gig_id", "").strip()

        if gig_id:
            if not gig_id.isdigit():
                return Response({
                    "success": False,
                    "message": "GIG ID must be a valid number.",
                    "data": None,
                }, status=status.HTTP_400_BAD_REQUEST)

            history = history.filter(gig_id=int(gig_id))

        search = request.query_params.get("search", "").strip()

        if search:
            history = history.filter(
                Q(gig__title__icontains=search)
                | Q(gig__brand__company_name__icontains=search)
                | Q(performed_by__email__icontains=search)
                | Q(note__icontains=search)
                | Q(action__icontains=search)
            )

        serializer = GigModerationHistorySerializer(
            history,
            many=True,
        )

        return Response({
            "success": True,
            "message": "GIG moderation history retrieved successfully.",
            "count": history.count(),
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class AdminApplicationListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only administrators can access applications.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        applications = (
            GigApplication.objects
            .select_related(
                "gig",
                "gig__brand",
                "gig__category",
                "student",
                "student__user",
            )
            .all()
            .order_by("-applied_at")
        )

        # Status filter
        status_filter = request.query_params.get(
            "status", ""
        ).strip()

        if status_filter and status_filter.upper() != "ALL":
            applications = applications.filter(
                status=status_filter.upper()
            )

        # GIG ID filter
        gig_id = request.query_params.get(
            "gig_id", ""
        ).strip()

        if gig_id:
            if not gig_id.isdigit():
                return Response({
                    "success": False,
                    "message": "GIG ID must be a valid number.",
                    "data": None,
                }, status=status.HTTP_400_BAD_REQUEST)

            applications = applications.filter(
                gig_id=int(gig_id)
            )

        # Search filter
        search = request.query_params.get(
            "search", ""
        ).strip()

        if search:
            applications = applications.filter(
                Q(gig__title__icontains=search)
                | Q(student__user__email__icontains=search)
                | Q(student__user__phone__icontains=search)
                | Q(cover_letter__icontains=search)
            )

        serializer = GigApplicationSerializer(
            applications,
            many=True,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "Applications retrieved successfully.",
            "count": applications.count(),
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class AdminApplicationDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        if not is_admin_user(request.user):
            return Response({
                "success": False,
                "message": "Only administrators can access application details.",
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        application = get_object_or_404(
            GigApplication.objects.select_related(
                "gig",
                "gig__brand",
                "gig__category",
                "student",
                "student__user",
            ),
            pk=pk,
        )

        serializer = GigApplicationSerializer(
            application,
            context={"request": request},
        )

        return Response({
            "success": True,
            "message": "Application details retrieved successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)



