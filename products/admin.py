from django.contrib import admin
from .models import Category, Product, ProductImage, Cart, CartItem


# Category Admin
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'is_active',
        'created_at',
    )

    search_fields = ('name',)

    list_filter = (
        'is_active',
        'created_at',
    )

    readonly_fields = ('created_at',)


# Product Image Inline
class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


# Product Admin
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'seller',
        'price',
        'stock',
        'status',
        'is_active',
        'created_at',
    )

    search_fields = (
        'name',
        'description',
        'seller__shop_name',
    )

    list_filter = (
        'status',
        'is_active',
        'categories',
        'created_at',
    )

    inlines = [ProductImageInline]

    readonly_fields = (
        'created_at',
        'updated_at',
    )


# Product Image Admin
@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):

    list_display = (
        'product',
        'image',
        'uploaded_at',
    )

    search_fields = ('product__name',)

    readonly_fields = ('uploaded_at',)


# Cart Admin
@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'created_at',
        'updated_at',
    )

    search_fields = (
        'user__full_name',
        'user__user_id',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )


# Cart Item Admin
@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):

    list_display = (
        'cart',
        'product',
        'quantity',
        'added_at',
    )

    search_fields = (
        'product__name',
        'cart__user__user_id',
    )

    readonly_fields = ('added_at',)