from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    message = "Only student accounts can access this resource."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "STUDENT"
        )