from rest_framework import permissions, viewsets

from apps.notifications.services import notify
from apps.users.models import User, UserRole
from apps.users.permissions import IsFounder
from .models import Startup
from .serializers import StartupSerializer


class StartupViewSet(viewsets.ModelViewSet):
    serializer_class = StartupSerializer

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [permissions.AllowAny()]
        return [IsFounder()]

    def get_queryset(self):
        queryset = Startup.objects.select_related("founder").order_by("-created_at")
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return queryset
        if self.request.user.is_authenticated and self.request.user.role == UserRole.FOUNDER:
            return queryset.filter(founder=self.request.user)
        return queryset.filter(status="published")

    def perform_create(self, serializer):
        startup = serializer.save(founder=self.request.user)
        if startup.status == "published":
            self._announce(startup)

    def perform_update(self, serializer):
        was_published = serializer.instance.status == "published"
        startup = serializer.save()
        if startup.status == "published" and not was_published:
            self._announce(startup)

    def _announce(self, startup):
        investors = User.objects.filter(role=UserRole.INVESTOR, is_active=True).values_list("id", flat=True)
        notify(investors, f"New startup published: {startup.name}", f"/startups/{startup.id}")
