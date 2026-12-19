
from rest_framework.permissions import BasePermission


class IsPlatformAdmin(BasePermission):

    message = "Only platform administrators can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.is_active
            and user.role == "ADMIN"
        )
