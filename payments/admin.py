
from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'order',
        'amount',
        'payment_method',
        'status',
        'transaction_reference',
        'created_at',
    )

    search_fields = (
        'order__order_number',
        'transaction_reference',
    )

    list_filter = (
        'payment_method',
        'status',
        'created_at',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )
