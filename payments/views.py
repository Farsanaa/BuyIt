
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from .models import Payment
from .forms import PaymentForm
from orders.models import Order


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

    if order.payments.filter(status='success').exists():
        messages.info(request, "Payment has already been completed.")
        return redirect('payments:payment_success', order_id=order.pk)

    if request.method == 'POST':
        form = PaymentForm(request.POST)

        if form.is_valid():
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
        {'order': order, 'form': form}
    )


# 2. Payment Success (Demo)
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
        messages.warning(request, "No successful payment found.")
        return redirect('payments:payment', order_id=order.pk)

    return render(
        request,
        'payments/payment_success.html',
        {'order': order, 'payment': payment}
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

    return render(
        request,
        'payments/payment_failed.html',
        {'order': order, 'payment': payment}
    )
