from rest_framework import permissions, viewsets

from .models import InvestorProfile
from .serializers import InvestorProfileSerializer


class InvestorProfileViewSet(viewsets.ModelViewSet):
    serializer_class = InvestorProfileSerializer

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        queryset = InvestorProfile.objects.select_related("user").order_by("-created_at")
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return queryset
        if not self.request.user.is_authenticated:
            return queryset.none()
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)