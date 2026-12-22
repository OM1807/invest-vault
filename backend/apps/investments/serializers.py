from django.utils import timezone
from rest_framework import serializers

from apps.notifications.services import notify

from apps.users.models import UserRole
from .models import Bid, BidStatus, FundingRound


class FundingRoundSerializer(serializers.ModelSerializer):
    startup_name = serializers.CharField(source="startup.name", read_only=True)

    class Meta:
        model = FundingRound
        fields = (
            "id",
            "startup",
            "startup_name",
            "name",
            "description",
            "target_amount",
            "minimum_ticket_size",
            "maximum_ticket_size",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")

    def validate(self, attrs):
        request = self.context["request"]
        if request.user.role != UserRole.FOUNDER:
            raise serializers.ValidationError(
                {"detail": "Only founders can create funding rounds."}
            )
        startup = attrs.get("startup")
        if startup and startup.founder_id != request.user.id:
            raise serializers.ValidationError({"startup": ["You can only use your own startup."]})
        low = attrs.get("minimum_ticket_size", getattr(self.instance, "minimum_ticket_size", None))
        high = attrs.get("maximum_ticket_size", getattr(self.instance, "maximum_ticket_size", None))
        if low is not None and high is not None and low > high:
            raise serializers.ValidationError({"maximum_ticket_size": ["Cannot be smaller than the minimum."]})
        return attrs


class BidSerializer(serializers.ModelSerializer):
    investor_name = serializers.CharField(source="investor.full_name", read_only=True)
    funding_round_name = serializers.CharField(source="funding_round.name", read_only=True)

    class Meta:
        model = Bid
        fields = (
            "id",
            "funding_round",
            "funding_round_name",
            "investor",
            "investor_name",
            "amount",
            "equity_requested",
            "message",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("investor", "status", "created_at", "updated_at")

    def validate(self, attrs):
        request = self.context["request"]
        if request.user.role != UserRole.INVESTOR:
            raise serializers.ValidationError(
                {"detail": "Only investors can place bids."}
            )
        funding_round = attrs.get("funding_round")
        if funding_round and funding_round.status != "open":
            raise serializers.ValidationError(
                {"detail": "Funding round is not accepting bids."}
            )
        amount = attrs.get("amount")
        if funding_round and amount is not None and not (
            funding_round.minimum_ticket_size <= amount <= funding_round.maximum_ticket_size
        ):
            raise serializers.ValidationError({"amount": ["Amount must be within the ticket size limits."]})
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["investor"] = request.user
        validated_data["status"] = BidStatus.PENDING
        return super().create(validated_data)


class BidDecisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bid
        fields = ("status",)

    def validate(self, attrs):
        if attrs.get("status") not in {BidStatus.ACCEPTED, BidStatus.REJECTED}:
            raise serializers.ValidationError({"status": ["Choose accepted or rejected."]})
        return attrs

    def update(self, instance, validated_data):
        # A single conditional UPDATE, so two decisions cannot both succeed.
        changed = Bid.objects.filter(pk=instance.pk, status=BidStatus.PENDING).update(
            status=validated_data["status"], updated_at=timezone.now()
        )
        if not changed:
            raise serializers.ValidationError({"detail": "This bid has already been decided."})
        instance.refresh_from_db()
        startup = instance.funding_round.startup
        notify([instance.investor_id], f"Your bid on {startup.name} was {instance.status}", f"/startups/{startup.id}")
        return instance
