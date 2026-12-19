
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    message = "Only student accounts can access this resource."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "STUDENT"
        )


class IsVerifiedStudent(BasePermission):
    """
    Allows access only to students whose university
    verification status is APPROVED.
    """

    message = (
        "Your university verification must be approved "
        "to access this feature."
    )

    def has_permission(self, request, view):

        if not request.user or not request.user.is_authenticated:
            return False

        if getattr(request.user, "role", None) != "STUDENT":
            return False

        try:
            student_profile = request.user.student_profile
            verification = student_profile.verification

            return verification.status == "APPROVED"

        except ObjectDoesNotExist:
            return False
