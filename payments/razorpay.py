"""Razorpay Standard Checkout and signed, idempotent capture notifications."""
import hmac
import json
import re

import urllib3
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from orders.models import Order, OrderItem
from products.models import Product
from .models import Payment


class GatewayError(Exception):
    pass


def api(path, payload=None):
    headers = urllib3.make_headers(
        basic_auth=f"{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}"
    )
    try:
        response = urllib3.request(
            "POST" if payload else "GET", "https://api.razorpay.com/v1/" + path,
            headers=headers, json=payload, retries=False, redirect=False, timeout=10,
        )
        if response.status != 200:
            raise GatewayError
        return response.json()
    except (urllib3.exceptions.HTTPError, ValueError) as exc:
        raise GatewayError from exc


def valid_signature(secret, data, signature):
    if not secret or not re.fullmatch("[0-9a-f]{64}", signature):
        return False
    expected = hmac.digest(secret.encode(), data, "sha256").hex()
    return hmac.compare_digest(expected, signature)


def inventory(order):
    totals = OrderItem.objects.filter(order=order).values("product_id").annotate(qty=Sum("quantity"))
    needed = {row["product_id"]: row["qty"] for row in totals}
    products = list(Product.objects.select_for_update().filter(
        pk__in=needed, is_active=True, status="available").order_by("pk"))
    if len(products) != len(needed) or any(p.stock < needed[p.pk] for p in products):
        return []
    return [(p, needed[p.pk]) for p in products]


@transaction.atomic
def settle(payment, data):
    order = Order.objects.select_for_update().get(pk=payment.order_id)
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if (data.get("order_id") != payment.razorpay_order_id
            or data.get("currency") != "INR" or data.get("amount") != int(order.total_amount * 100)
            or payment.amount != order.total_amount or data.get("status") != "captured"
            or data.get("captured") is not True or data.get("amount_refunded", 0)
            or not re.fullmatch(r"pay_[A-Za-z0-9]+", data.get("id", ""))):
        return False
    if payment.status == "success":
        return payment.transaction_reference == data["id"]
    if order.status != "pending" or order.payments.filter(status="success").exists():
        return False
    stock = inventory(order)
    payment.transaction_reference = data["id"]
    payment.payment_method = data.get("method") if data.get("method") in dict(Payment.PAYMENT_METHODS) else "razorpay"
    payment.status = "success"
    payment.save()
    if stock:
        for product, qty in stock:
            product.stock -= qty
            if not product.stock:
                product.status = "out_of_stock"
            product.save(update_fields=["stock", "status", "updated_at"])
        order.status = "confirmed"
    else:
        # The payment was captured. Never ask the buyer to pay a second time.
        order.status = "payment_review"
    order.save(update_fields=["status", "updated_at"])
    return True


def checkout(request, order):
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        return HttpResponse("Razorpay is not configured. Payment is unavailable.", status=503)
    if request.method == "GET":
        return render(request, "payments/razorpay.html", {"order": order})
    if request.method != "POST" or request.POST.get("action") not in ("start", "verify"):
        return HttpResponse("Invalid checkout request.", status=400)
    try:
        if request.POST["action"] == "verify":
            payment = order.payments.filter(razorpay_order_id__isnull=False).first()
            pid = request.POST.get("razorpay_payment_id", "")
            if (not payment or not re.fullmatch("pay_[A-Za-z0-9]+", pid)
                    or request.POST.get("razorpay_order_id") != payment.razorpay_order_id
                    or not valid_signature(settings.RAZORPAY_KEY_SECRET,
                        f"{payment.razorpay_order_id}|{pid}".encode(),
                        request.POST.get("razorpay_signature", ""))):
                return HttpResponse("Invalid signature.", status=400)
            data = api("payments/" + pid)
            if data.get("id") != pid or not settle(payment, data):
                return HttpResponse("Payment not confirmed. Check your orders before retrying.", status=409)
            return redirect("payments:payment_success", order_id=order.pk)

        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk, buyer=request.user)
            if order.status != "pending" or not inventory(order) or order.total_amount < 1:
                return HttpResponse("Check the order, available stock and minimum amount of INR 1.", status=409)
            amount = int(order.total_amount * 100)
            payment = order.payments.filter(razorpay_order_id__isnull=False).first()
            if payment is None:
                result = api("orders", {"amount": amount, "currency": "INR", "receipt": order.order_number})
                if (result.get("amount") != amount or result.get("currency") != "INR"
                        or not re.fullmatch("order_[A-Za-z0-9]+", result.get("id", ""))):
                    raise GatewayError
                payment = Payment.objects.create(order=order, payment_method="razorpay",
                    amount=order.total_amount, razorpay_order_id=result["id"])
            elif payment.amount != order.total_amount or payment.status != "pending":
                return HttpResponse("Check your order status.", status=409)
        options = {"key": settings.RAZORPAY_KEY_ID, "order_id": payment.razorpay_order_id,
                   "name": "BuyIt", "currency": "INR", "amount": amount}
        return render(request, "payments/razorpay.html", {"order": order, "options": options})
    except GatewayError:
        return HttpResponse("Cannot reach Razorpay. Check your order before retrying.", status=502)


@csrf_exempt
@require_POST
def webhook(request):
    if settings.DEMO or not valid_signature(settings.RAZORPAY_WEBHOOK_SECRET, request.body,
                                           request.headers.get("X-Razorpay-Signature", "")):
        return HttpResponse(status=403)
    try:
        event = json.loads(request.body)
        if event["event"] != "payment.captured":
            return HttpResponse(status=204)
        data = event["payload"]["payment"]["entity"]
        if not data["order_id"]:
            return HttpResponse(status=400)
        payment = Payment.objects.get(razorpay_order_id=data["order_id"])
    except (KeyError, ValueError, TypeError, Payment.DoesNotExist):
        return HttpResponse(status=400)
    return HttpResponse(status=204 if settle(payment, data) else 409)
