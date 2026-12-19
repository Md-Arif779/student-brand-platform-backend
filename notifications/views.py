
from django.core.exceptions import ValidationError

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Notification
from .serializers import NotificationSerializer
from .services import NotificationService


class NotificationListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(
            recipient=request.user
        )

        unread_count = notifications.filter(is_read=False).count()

        serializer = NotificationSerializer(
            notifications,
            many=True,
        )

        return Response({
            "success": True,
            "count": notifications.count(),
            "unread_count": unread_count,
            "data": serializer.data,
        }, status=status.HTTP_200_OK)


class NotificationReadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, notification_id):
        try:
            notification = NotificationService.mark_as_read(
                notification_id=notification_id,
                user=request.user,
            )
        except ValidationError as exc:
            return Response({
                "success": False,
                "message": exc.messages[0],
            }, status=status.HTTP_404_NOT_FOUND)

        return Response({
            "success": True,
            "message": "Notification marked as read.",
            "data": NotificationSerializer(notification).data,
        }, status=status.HTTP_200_OK)


class NotificationMarkAllReadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        updated_count = NotificationService.mark_all_as_read(
            user=request.user
        )

        return Response({
            "success": True,
            "message": "All notifications marked as read.",
            "updated_count": updated_count,
        }, status=status.HTTP_200_OK)
