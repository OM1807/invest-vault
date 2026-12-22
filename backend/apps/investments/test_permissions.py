from apps.investments.models import Bid
from apps.investments.tests import InvestmentsAPITests as Base


class PermissionTests(Base):
    test_investor_can_create_bid_and_founder_can_accept_it = None

    def test_investor_cannot_delete_founder_data(self):
        self.client.force_authenticate(self.investor)
        for url in (f"/api/startups/{self.startup.id}/", f"/api/investments/funding-rounds/{self.funding_round.id}/"):
            self.assertEqual(self.client.delete(url).status_code, 403)

    def test_decision_is_final(self):
        bid = Bid.objects.create(funding_round=self.funding_round, investor=self.investor, amount=5000, equity_requested=5)
        url = f"/api/investments/bids/{bid.id}/"
        self.client.force_authenticate(self.founder)
        self.assertEqual(self.client.patch(url, {"status": "accepted"}).status_code, 200)
        self.assertEqual(self.client.patch(url, {"status": "rejected"}).status_code, 400)
        self.client.force_authenticate(self.investor)
        self.assertEqual(self.client.patch(url, {"status": "pending"}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 400)

    def test_amount_outside_limits_is_400(self):
        self.client.force_authenticate(self.investor)
        data = {"funding_round": self.funding_round.id, "amount": 5, "equity_requested": 5}
        self.assertEqual(self.client.post("/api/investments/bids/", data).status_code, 400)
