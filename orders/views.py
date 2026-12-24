
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from .models import Order, Delivery
from .forms import DeliveryForm


# 1. My Orders
@login_required
def my_orders(request):
    orders = Order.objects.filter(
        buyer=request.user
    ).order_by('-created_at')

    return render(
        request,
        'orders/my_orders.html',
        {'orders': orders}
    )


# 2. Order Details
@login_required
def order_detail(request, pk):
    order = get_object_or_404(
        Order,
        pk=pk,
        buyer=request.user
    )

    return render(
        request,
        'orders/order_detail.html',
        {'order': order}
    )


# 3. Checkout
@login_required
def checkout(request, order_id):
    order = get_object_or_404(
        Order,
        pk=order_id,
        buyer=request.user,
        status='pending'
    )

    if hasattr(order, 'delivery'):
        messages.info(request, "Delivery details are already submitted.")
        return redirect('orders:order_detail', pk=order.pk)

    if request.method == 'POST':
        form = DeliveryForm(request.POST)

        if form.is_valid():
            delivery = form.save(commit=False)
            delivery.order = order
            delivery.save()

            messages.success(
                request,
                "Delivery details saved successfully!"
            )
            return redirect('orders:order_detail', pk=order.pk)

    else:
        form = DeliveryForm()

    return render(
        request,
        'orders/checkout.html',
        {'form': form, 'order': order}
    )


# 4. Cancel Order
@login_required
@require_POST
def cancel_order(request, pk):
    order = get_object_or_404(
        Order,
        pk=pk,
        buyer=request.user
    )

    if order.status == 'pending':
        order.status = 'cancelled'
        order.save()
        messages.success(request, "Order cancelled successfully!")
    else:
        messages.warning(
            request,
            "Only pending orders can be cancelled."
        )

    return redirect('orders:my_orders')
