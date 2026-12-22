from apps.investments.tests import InvestmentsAPITests as Base


class NotificationTests(Base):
    test_investor_can_create_bid_and_founder_can_accept_it = None

    def test_bid_notifies_founder_only(self):
        self.client.force_authenticate(self.investor)
        data = {"funding_round": self.funding_round.id, "amount": 5000, "equity_requested": 5}
        self.client.post("/api/investments/bids/", data)
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 0)
        self.client.force_authenticate(self.founder)
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 1)
        self.client.post("/api/notifications/")
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 0)
