import hmac
import json
from unittest.mock import patch

from django.test import TestCase, override_settings

from accounts.models import User
from orders.models import Delivery, Order, OrderItem
from products.models import Product
from sellers.models import SellerProfile


@override_settings(DEMO=False, RAZORPAY_KEY_ID="rzp_test_sample", RAZORPAY_KEY_SECRET="test",
                   RAZORPAY_WEBHOOK_SECRET="hook")
class RazorpayTests(TestCase):
    def setUp(self):
        buyer = User.objects.create(user_id="student", contact="test@example.com")
        shop = SellerProfile.objects.create(user=buyer, shop_name="Store")
        self.product = Product.objects.create(name="Book", seller=shop, price=10, stock=2)
        self.order = Order.objects.create(buyer=buyer, seller=shop, total_amount=10)
        OrderItem.objects.create(product=self.product, order=self.order, price=10, subtotal=10)
        Delivery.objects.create(order=self.order, delivery_method="college_pickup", phone="123")
        self.client.force_login(buyer)
        self.url = f"/payments/payment/{self.order.pk}/"
        self.data = dict(id="pay_A", order_id="order_X", status="captured", amount=1000,
                         currency="INR", captured=True, method="upi")
        with patch("payments.razorpay.api", return_value=dict(
                id="order_X", amount=1000, currency="INR")) as api:
            for _ in range(2):
                self.assertContains(self.client.post(self.url, {"action": "start"}), "order_X")
            api.assert_called_once()
        self.callback = dict(action="verify", razorpay_order_id="order_X",
            razorpay_payment_id="pay_A",
            razorpay_signature=hmac.digest(b"test", b"order_X|pay_A", "sha256").hex())

    def notify(self, valid=True):
        body = json.dumps({"event": "payment.captured",
                           "payload": {"payment": {"entity": self.data}}}).encode()
        return self.client.post("/payments/razorpay/webhook/", body, content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=hmac.digest(b"hook" if valid else b"wrong", body, "sha256").hex())

    def test_signature_and_amount(self):
        self.assertEqual(self.notify(False).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"action": "success"}).status_code, 400)
        forged = dict(self.callback, razorpay_signature="a"*64)
        self.assertEqual(self.client.post(self.url, forged).status_code, 400)
        with patch("payments.razorpay.api", return_value=dict(self.data, amount=1)):
            self.assertEqual(self.client.post(self.url, self.callback).status_code, 409)
        self.assertEqual(self.order.payments.get().status, "pending")

    def test_callback_then_duplicate_webhooks(self):
        with patch("payments.razorpay.api", return_value=self.data):
            self.assertEqual(self.client.post(self.url, self.callback).status_code, 302)
        for _ in range(2):
            self.assertEqual(self.notify().status_code, 204)
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertEqual(self.order.status, "confirmed")

    def test_capture_after_stock_change(self):
        Product.objects.update(stock=0)
        self.assertEqual(self.notify().status_code, 204)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "payment_review")
        self.assertEqual(self.order.payments.get().transaction_reference, "pay_A")
