from django.shortcuts import render

# Create your views here.
from rest_framework.response import Response
from rest_framework.views import APIView


class HelloAPIView(APIView):
    def get(self, request):
        return Response(
            {
                "success": True,
                "message": "Student Brand Platform API is working.",
            }
        )