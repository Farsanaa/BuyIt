
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
import uuid


class Order(models.Model):

    ORDER_STATUS = [
        ('pending', 'Pending'),
        ('payment_review', 'Paid - inventory review required'),
        ('confirmed', 'Confirmed'),
        ('preparing', 'Preparing'),
        ('ready_for_pickup', 'Ready for Pickup'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    order_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False
    )

    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='orders'
    )

    seller = models.ForeignKey(
        'sellers.SellerProfile',
        on_delete=models.PROTECT,
        related_name='received_orders'
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    status = models.CharField(
        max_length=30,
        choices=ORDER_STATUS,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"BUY-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='order_items'
    )

    product_name = models.CharField(max_length=200)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )

    subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    def __str__(self):
        return f"{self.product_name} - {self.quantity}"


class Delivery(models.Model):

    DELIVERY_METHODS = [
        ('college_pickup', 'College Delivery'),
        ('seller_delivery', 'Seller Delivery'),
    ]

    DELIVERY_STATUS = [
        ('pending', 'Pending'),
        ('ready_for_pickup', 'Ready for Pickup'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
    ]

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='delivery'
    )

    delivery_method = models.CharField(
        max_length=30,
        choices=DELIVERY_METHODS
    )

    phone = models.CharField(max_length=15)

    # Seller delivery details
    address = models.TextField(blank=True)

    # College delivery details
    class_name = models.CharField(
        max_length=100,
        blank=True
    )

    year = models.CharField(
        max_length=30,
        blank=True
    )

    room_number = models.CharField(
        max_length=50,
        blank=True
    )

    # Kept temporarily for compatibility with existing code
    pickup_location = models.CharField(
        max_length=200,
        blank=True
    )

    status = models.CharField(
        max_length=30,
        choices=DELIVERY_STATUS,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Delivery for {self.order.order_number}"
