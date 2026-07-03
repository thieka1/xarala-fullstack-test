import hmac
import hashlib
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from .models import Order, PaymentEvent

SECRET = "XARALA_SECRET"


def sign(data):
    amount_str = str(Decimal(str(data["amount"])))
    message = f"{data['transaction_id']}{data['order_id']}{data['status']}{amount_str}{data['timestamp']}"
    return hmac.new(SECRET.encode(), message.encode(), hashlib.sha256).hexdigest()


def make_payload(**overrides):
    data = {
        "transaction_id": "TX100",
        "order_id": 1,
        "status": "success",
        "amount": "15000.00",
        "timestamp": "2026-07-03T10:00:00Z",
    }
    data.update(overrides)
    data["signature"] = sign(data)
    return data


class PaymentWebhookTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.order = Order.objects.create(id=1, amount=Decimal("15000.00"))
        self.url = "/webhooks/payment"

    def test_valid_payment_marks_order_paid(self):
        payload = make_payload()
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "PAID")
        self.assertEqual(PaymentEvent.objects.count(), 1)

    def test_replay_same_webhook_is_idempotent(self):
        payload = make_payload()
        r1 = self.client.post(self.url, payload, format="json")
        r2 = self.client.post(self.url, payload, format="json")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        # Un seul PaymentEvent créé malgré le rejeu
        self.assertEqual(PaymentEvent.objects.count(), 1)

    def test_amount_mismatch_is_not_validated_and_logged(self):
        payload = make_payload(amount="9999.00")
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "PENDING")
        # L'anomalie est bien tracée
        event = PaymentEvent.objects.get(transaction_id="TX100")
        self.assertFalse(event.processed)

    def test_invalid_signature_is_rejected(self):
        payload = make_payload()
        payload["signature"] = "totally_wrong_signature"
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(PaymentEvent.objects.count(), 0)

    def test_order_not_found(self):
        payload = make_payload(order_id=9999)
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 404)

    def test_failed_status_marks_order_failed(self):
        payload = make_payload(status="failed")
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "FAILED")