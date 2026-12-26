
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.views.decorators.http import require_POST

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
        return redirect(
            'payments:payment_success',
            order_id=order.pk
        )

    # Handle simulated payment success or failure
    if request.method == 'POST' and request.POST.get('action') in ['success', 'failed']:

        payment_id = request.POST.get('payment_id')

        with transaction.atomic():
            payment = get_object_or_404(
                Payment.objects.select_for_update(),
                pk=payment_id,
                order=order,
                status='pending'
            )

            if request.POST.get('action') == 'success':
                payment.status = 'success'
                payment.transaction_reference = (
                    f"DEMO-{payment.pk}-{order.order_number}"
                )
                payment.save()

                if order.status == 'pending':
                    order.status = 'confirmed'
                    order.save(update_fields=['status', 'updated_at'])

                messages.success(
                    request,
                    "Demo payment completed successfully!"
                )

                return redirect(
                    'payments:payment_success',
                    order_id=order.pk
                )

            else:
                payment.status = 'failed'
                payment.save()

                messages.error(
                    request,
                    "Demo payment failed. Please try again."
                )

                return redirect(
                    'payments:payment_failed',
                    order_id=order.pk
                )

    # Handle payment method selection
    if request.method == 'POST':
        form = PaymentForm(request.POST)

        if form.is_valid():

            # Reuse an existing pending payment instead of
            # creating unnecessary duplicate pending records.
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
