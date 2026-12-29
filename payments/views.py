
from django.conf import settings
from .razorpay import checkout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.views.decorators.http import require_POST

from .models import Payment
from .forms import PaymentForm

from orders.models import Order, OrderItem
from products.models import Product


# 1. Payment Page
@login_required
def payment(request, order_id):

    order = get_object_or_404(
        Order,
        pk=order_id,
        buyer=request.user
    )

    if order.status == 'cancelled':
        messages.error(request, "This order has been cancelled.")
        return redirect('orders:my_orders')

    # Check whether payment is already completed
    if order.payments.filter(status='success').exists():
        messages.info(request, "Payment has already been completed.")
        return redirect(
            'payments:payment_success',
            order_id=order.pk
        )

    # Delivery details must be submitted before payment
    if not hasattr(order, 'delivery'):
        messages.warning(
            request,
            "Please submit your delivery details before payment."
        )
        return redirect(
            'orders:checkout',
            order_id=order.pk
        )

    if not settings.DEMO:
        return checkout(request, order)

    # Handle simulated payment success or failure
    if request.method == 'POST' and request.POST.get('action') in ['success', 'failed']:

        payment_id = request.POST.get('payment_id')

        with transaction.atomic():

            # Lock the order to prevent duplicate successful payments
            locked_order = get_object_or_404(
                Order.objects.select_for_update(),
                pk=order_id,
                buyer=request.user
            )

            if locked_order.status == 'cancelled':
                messages.error(
                    request,
                    "This order has been cancelled."
                )
                return redirect('orders:my_orders')

            # Recheck successful payment inside the transaction
            if locked_order.payments.filter(status='success').exists():
                messages.info(
                    request,
                    "Payment has already been completed."
                )
                return redirect(
                    'payments:payment_success',
                    order_id=locked_order.pk
                )

            payment = get_object_or_404(
                Payment.objects.select_for_update(),
                pk=payment_id,
                order=locked_order,
                status='pending'
            )

            # Simulated successful payment
            if request.POST.get('action') == 'success':

                # Get all items belonging to this order
                order_items = list(
                    OrderItem.objects.filter(order=locked_order)
                )

                if not order_items:
                    messages.error(
                        request,
                        "This order has no products."
                    )
                    return redirect(
                        'payments:payment',
                        order_id=locked_order.pk
                    )

                # Lock all products before checking stock
                product_ids = [
                    item.product_id for item in order_items
                ]

                locked_products = Product.objects.select_for_update().filter(
                    pk__in=product_ids
                )

                products = {
                    product.pk: product
                    for product in locked_products
                }

                # Validate stock before deducting anything
                for item in order_items:

                    product = products.get(item.product_id)

                    if (
                        not product
                        or not product.is_active
                        or product.status == 'inactive'
                    ):
                        messages.error(
                            request,
                            f"{item.product_name} is no longer available."
                        )
                        return redirect(
                            'payments:payment',
                            order_id=locked_order.pk
                        )

                    if product.stock < item.quantity:
                        messages.error(
                            request,
                            f"Sorry! Only {product.stock} units of "
                            f"{product.name} are currently available. "
                            "Please contact the seller."
                        )
                        return redirect(
                            'payments:payment',
                            order_id=locked_order.pk
                        )

                # Deduct stock only after all products pass validation
                for item in order_items:

                    product = products[item.product_id]

                    product.stock -= item.quantity

                    if product.stock == 0:
                        product.status = 'out_of_stock'
                    else:
                        product.status = 'available'

                    product.save(
                        update_fields=['stock', 'status', 'updated_at']
                    )

                # Mark payment successful
                payment.status = 'success'
                payment.transaction_reference = (
                    f"DEMO-{payment.pk}-{locked_order.order_number}"
                )
                payment.save()

                # Confirm the order
                locked_order.status = 'confirmed'
                locked_order.save(
                    update_fields=['status', 'updated_at']
                )

                messages.success(
                    request,
                    "Demo payment completed successfully!"
                )

                return redirect(
                    'payments:payment_success',
                    order_id=locked_order.pk
                )

            # Simulated failed payment
            else:

                payment.status = 'failed'
                payment.save()

                messages.error(
                    request,
                    "Demo payment failed. Please try again."
                )

                return redirect(
                    'payments:payment_failed',
                    order_id=locked_order.pk
                )

    # Handle payment method selection
    if request.method == 'POST':

        form = PaymentForm(request.POST)

        if form.is_valid():

            # Reuse an existing pending payment
            payment = order.payments.filter(
                status='pending'
            ).order_by('-created_at').first()

            if payment:

                payment.payment_method = form.cleaned_data['payment_method']
                payment.amount = order.total_amount

                payment.save(
                    update_fields=[
                        'payment_method',
                        'amount',
                        'updated_at'
                    ]
                )

            else:

                payment = form.save(commit=False)
                payment.order = order
                payment.amount = order.total_amount
                payment.status = 'pending'
                payment.save()

            return render(
                request,
                'payments/payment.html',
                {
                    'order': order,
                    'payment': payment,
                    'demo_mode': True
                }
            )

    else:
        form = PaymentForm()

    return render(
        request,
        'payments/payment.html',
        {
            'order': order,
            'form': form
        }
    )


# 2. Payment Success
@login_required
def payment_success(request, order_id):

    order = get_object_or_404(
        Order,
        pk=order_id,
        buyer=request.user
    )

    payment = order.payments.filter(
        status='success'
    ).order_by('-created_at').first()

    if not payment:
        messages.warning(
            request,
            "No successful payment found."
        )
        return redirect(
            'payments:payment',
            order_id=order.pk
        )

    return render(
        request,
        'payments/payment_success.html',
        {
            'order': order,
            'payment': payment
        }
    )


# 3. Payment Failed
@login_required
def payment_failed(request, order_id):

    order = get_object_or_404(
        Order,
        pk=order_id,
        buyer=request.user
    )

    payment = order.payments.filter(
        status='failed'
    ).order_by('-created_at').first()

    if not payment:
        messages.info(
            request,
            "No failed payment attempt found."
        )
        return redirect(
            'payments:payment',
            order_id=order.pk
        )

    return render(
        request,
        'payments/payment_failed.html',
        {
            'order': order,
            'payment': payment
        }
    )
