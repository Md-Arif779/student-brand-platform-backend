
from django.urls import path

from .views import (
    NotificationListAPIView,
    NotificationReadAPIView,
    NotificationMarkAllReadAPIView,
)

urlpatterns = [
    path("", NotificationListAPIView.as_view(), name="notification-list"),
    path(
        "mark-all-read/",
        NotificationMarkAllReadAPIView.as_view(),
        name="notification-mark-all-read",
    ),
    path(
        "<int:notification_id>/read/",
        NotificationReadAPIView.as_view(),
        name="notification-mark-read",
    ),
]
