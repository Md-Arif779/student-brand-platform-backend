from django.urls import path

from .views import (
    ContractListAPIView,
    ContractDetailAPIView,
)

urlpatterns = [
    path("", ContractListAPIView.as_view(), name="contract-list"),
    path("<int:pk>/", ContractDetailAPIView.as_view(), name="contract-detail"),
]