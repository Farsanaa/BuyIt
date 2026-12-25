
from django.contrib import admin
from .models import Order, OrderItem, Delivery


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class DeliveryInline(admin.StackedInline):
    model = Delivery
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'buyer',
        'seller',
        'total_amount',
        'status',
        'created_at',
    )

    search_fields = (
        'order_number',
        'buyer__user_id',
        'buyer__full_name',
        'seller__shop_name',
    )

    list_filter = ('status', 'created_at')

    inlines = [OrderItemInline, DeliveryInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product_name', 'price', 'quantity', 'subtotal')
    search_fields = ('product_name', 'order__order_number')


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ('order', 'delivery_method', 'status', 'phone')
    list_filter = ('delivery_method', 'status')
    search_fields = ('order__order_number', 'phone')
