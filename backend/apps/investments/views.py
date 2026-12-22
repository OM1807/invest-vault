from rest_framework import permissions, viewsets
from rest_framework.exceptions import ValidationError

from apps.notifications.services import notify
from apps.users.models import UserRole
from apps.users.permissions import IsFounder, IsInvestor
from .models import Bid, BidStatus, FundingRound
from .serializers import BidDecisionSerializer, BidSerializer, FundingRoundSerializer


class FundingRoundViewSet(viewsets.ModelViewSet):
    serializer_class = FundingRoundSerializer

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [permissions.AllowAny()]
        return [IsFounder()]

    def get_queryset(self):
        queryset = FundingRound.objects.select_related("startup", "startup__founder").order_by("-created_at")
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return queryset
        if self.request.user.is_authenticated and self.request.user.role == UserRole.FOUNDER:
            queryset = queryset.filter(startup__founder=self.request.user)
        else:
            queryset = queryset.filter(status="open")
        startup_id = self.request.query_params.get("startup", "")
        if startup_id.isdigit():
            queryset = queryset.filter(startup_id=startup_id)
        return queryset

    def perform_create(self, serializer):
        serializer.save()


class BidViewSet(viewsets.ModelViewSet):
    serializer_class = BidSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"create", "destroy"}:
            return [IsInvestor()]
        if self.action == "partial_update":
            return [IsFounder()]
        return [permissions.IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "partial_update":
            return BidDecisionSerializer
        return BidSerializer

    def perform_create(self, serializer):
        bid = serializer.save()
        startup = bid.funding_round.startup
        notify([startup.founder_id], f"New bid of {bid.amount} on {startup.name}", "/dashboard")

    def get_queryset(self):
        queryset = Bid.objects.select_related("funding_round", "funding_round__startup", "investor").order_by("-created_at")
        user = self.request.user
        if not user.is_staff:
            if user.role == UserRole.FOUNDER:
                queryset = queryset.filter(funding_round__startup__founder=user)
            else:
                queryset = queryset.filter(investor=user)
        round_id = self.request.query_params.get("funding_round", "")
        if round_id.isdigit():
            queryset = queryset.filter(funding_round_id=round_id)
        return queryset

    def perform_destroy(self, instance):
        if instance.status != BidStatus.PENDING:
            raise ValidationError({"detail": "Only pending bids can be withdrawn."})
        instance.delete()
