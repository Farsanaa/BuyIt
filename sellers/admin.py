from django.contrib import admin
from .models import SellerProfile


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):

    list_display = (
        "shop_name",
        "user",
        "phone",
        "is_active",
        "created_at",
    )

    search_fields = (
        "shop_name",
        "user__user_id",
        "user__full_name",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    readonly_fields = (
        "created_at",
    )