
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.db.models import Prefetch

from .models import Order, OrderItem, Delivery
from .forms import DeliveryForm

from products.models import Cart, CartItem, Product
from sellers.models import SellerProfile
from payments.models import Payment


# 1. My Orders
@login_required
def my_orders(request):
    orders = Order.objects.filter(
        buyer=request.user
    ).select_related(
        'seller'
    ).prefetch_related(
        Prefetch(
            'payments',
            queryset=Payment.objects.order_by('-created_at'),
            to_attr='ordered_payments'
        )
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
        Order.objects.select_related(
            'seller',
            'delivery'
        ).prefetch_related(
            Prefetch(
                'payments',
                queryset=Payment.objects.order_by('-created_at'),
                to_attr='ordered_payments'
            )
        ),
        pk=pk,
        buyer=request.user
    )

    order_items = OrderItem.objects.filter(order=order)

    return render(
        request,
        'orders/order_detail.html',
        {
            'order': order,
            'order_items': order_items
        }
    )

# 3. Create Order from Cart for One Seller
@login_required
@require_POST
def create_order(request, seller_id):

    cart = Cart.objects.filter(
        user=request.user
    ).first()

    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect('products:cart')

    seller = get_object_or_404(
        SellerProfile,
        pk=seller_id,
        is_active=True
    )

    with transaction.atomic():

        cart_items = list(
            CartItem.objects.select_for_update().filter(
                cart=cart,
                product__seller=seller
            )
        )

        if not cart_items:
            messages.warning(
                request,
                "No products from this seller are in your cart."
            )
            return redirect('products:cart')

        product_ids = [item.product_id for item in cart_items]

        locked_products = Product.objects.select_for_update().filter(
            pk__in=product_ids
        )

        products = {
            product.pk: product
            for product in locked_products
        }

        total_amount = Decimal('0.00')

        # Check product availability and stock
        for item in cart_items:
            product = products.get(item.product_id)

            if (
                not product
                or product.seller_id != seller.pk
                or not product.is_active
                or product.status != 'available'
            ):
                messages.error(
                    request,
                    f"{item.product.name} is no longer available."
                )
                return redirect('products:cart')

            if item.quantity > product.stock:
                messages.error(
                    request,
                    f"Only {product.stock} units of {product.name} are available."
                )
                return redirect('products:cart')

            total_amount += product.price * item.quantity

        # Create one order for this seller
        order = Order.objects.create(
            buyer=request.user,
            seller=seller,
            total_amount=total_amount
        )

        # Create order items with price snapshots
        for item in cart_items:
            product = products[item.product_id]

            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                price=product.price,
                quantity=item.quantity,
                subtotal=product.price * item.quantity
            )

        # Remove only this seller's items from the cart
        CartItem.objects.filter(
            pk__in=[item.pk for item in cart_items]
        ).delete()

    messages.success(
        request,
        f"Order {order.order_number} created successfully!"
    )

    return redirect(
        'orders:checkout',
        order_id=order.pk
    )


# 4. Buy Now - Create Order for a Single Product
@login_required
@require_POST
def buy_now(request, product_id):

    with transaction.atomic():

        product = get_object_or_404(
            Product.objects.select_for_update().select_related('seller'),
            pk=product_id,
            is_active=True,
            status='available',
            seller__is_active=True
        )

        if product.stock < 1:
            messages.error(
                request,
                "This product is out of stock."
            )
            return redirect(
                'products:product_detail',
                pk=product.pk
            )

        # Create an order for one unit
        order = Order.objects.create(
            buyer=request.user,
            seller=product.seller,
            total_amount=product.price
        )

        # Create the order item
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.name,
            price=product.price,
            quantity=1,
            subtotal=product.price
        )

    messages.success(
        request,
        f"Order {order.order_number} created successfully!"
    )

    return redirect(
        'orders:checkout',
        order_id=order.pk
    )


# 5. Checkout - Submit Delivery Details
@login_required
def checkout(request, order_id):
    order = get_object_or_404(
        Order,
        pk=order_id,
        buyer=request.user,
        status='pending'
    )

    if hasattr(order, 'delivery'):
        messages.info(
            request,
            "Delivery details are already submitted. Please complete your payment."
        )
        return redirect(
            'payments:payment',
            order_id=order.pk
        )

    if request.method == 'POST':
        form = DeliveryForm(request.POST)

        if form.is_valid():
            delivery = form.save(commit=False)
            delivery.order = order
            delivery.save()

            messages.success(
                request,
                "Delivery details saved successfully! Please complete your payment."
            )

            return redirect(
                'payments:payment',
                order_id=order.pk
            )

    else:
        form = DeliveryForm()

    return render(
        request,
        'orders/checkout.html',
        {
            'form': form,
            'order': order
        }
    )


# 6. Cancel Order
@login_required
@require_POST
@transaction.atomic
def cancel_order(request, pk):
    order = get_object_or_404(
        Order.objects.select_for_update(),
        pk=pk,
        buyer=request.user
    )

    if order.payments.filter(razorpay_order_id__isnull=False, status='pending').exists():
        messages.warning(request, "Payment is in progress. Contact support to cancel this order.")
    elif order.status == 'pending':
        order.status = 'cancelled'
        order.save(
            update_fields=['status', 'updated_at']
        )

        messages.success(
            request,
            "Order cancelled successfully!"
        )
    else:
        messages.warning(
            request,
            "Only pending orders can be cancelled."
        )

    return redirect('orders:my_orders')
