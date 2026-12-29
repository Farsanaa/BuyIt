
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db.models import Q, Count
from django.db import transaction
from django.core.paginator import Paginator

from .models import Product, Category, ProductImage, Cart, CartItem
from .forms import ProductForm
from sellers.models import SellerProfile


# 1. Home Page
def home(request):
    products = Product.objects.filter(
        is_active=True,
        status='available'
    ).select_related(
        'seller', 'seller__user'
    ).prefetch_related(
        'images', 'categories'
    ).order_by('-created_at')[:8]

    categories = Category.objects.filter(is_active=True)

    return render(request, 'products/home.html', {
        'products': products,
        'categories': categories,
    })


# 2. Common Product Listing and Search Logic
def _product_listing(request):

    products = Product.objects.filter(
        is_active=True
    ).exclude(
        status='inactive'
    )

    # Search
    query = request.GET.get('q', '').strip()

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(seller__shop_name__icontains=query) |
            Q(categories__name__icontains=query)
        )

    # Category filter
    category_id = request.GET.get('category')

    selected_category = None

    if category_id and (not category_id.isascii() or not category_id.isdecimal()
                        or len(category_id) > 18):
        from django.http import Http404
        raise Http404("Invalid category")
    if category_id:
        selected_category = Category.objects.filter(
            pk=category_id,
            is_active=True
        ).first()

        if selected_category:
            products = products.filter(
                categories=selected_category
            )

    # Sorting
    sort = request.GET.get('sort', '')

    if sort == 'newest':
        products = products.order_by('-created_at')

    elif sort == 'price_low':
        products = products.order_by('price')

    else:
        products = products.order_by('-created_at')

    # Load related data efficiently
    products = products.select_related(
        'seller', 'seller__user'
    ).prefetch_related(
        'images', 'categories'
    ).distinct()

    # Pagination: 12 products per page
    paginator = Paginator(products, 12)

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.filter(is_active=True)

    return render(request, 'products/product_list.html', {
        'products': page_obj,
        'categories': categories,
        'selected_category': selected_category,
        'query': query,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
    })


# 3. Product List
def product_list(request):
    return _product_listing(request)


# 4. Product Details
def product_detail(request, pk):

    product = get_object_or_404(
        Product.objects.select_related(
            'seller', 'seller__user'
        ).prefetch_related(
            'images', 'categories'
        ).filter(
            is_active=True
        ).exclude(
            status='inactive'
        ),
        pk=pk
    )

    related_products = Product.objects.filter(
        seller=product.seller,
        is_active=True,
        status='available'
    ).exclude(
        pk=product.pk
    ).select_related(
        'seller', 'seller__user'
    ).prefetch_related(
        'images', 'categories'
    )[:4]

    return render(request, 'products/product_detail.html', {
        'product': product,
        'related_products': related_products,
    })


# 5. Add Product
@login_required
def add_product(request):

    seller = SellerProfile.objects.filter(
        user=request.user,
        is_active=True
    ).first()

    if not seller:
        messages.warning(
            request,
            "Please create an active seller profile before adding products."
        )
        return redirect('sellers:become_seller')

    if request.method == 'POST':

        form = ProductForm(request.POST, request.FILES)

        if form.is_valid():

            with transaction.atomic():

                product = form.save(commit=False)
                product.seller = seller

                if product.stock == 0:
                    product.status = 'out_of_stock'
                else:
                    product.status = 'available'

                product.save()
                form.save_m2m()

                for image in form.cleaned_data['images']:
                    ProductImage.objects.create(
                        product=product,
                        image=image
                    )

            messages.success(
                request,
                "Product added successfully!"
            )

            return redirect(
                'products:product_detail',
                pk=product.pk
            )

    else:
        form = ProductForm()

    return render(request, 'products/add_product.html', {
        'form': form,
    })


# 6. Edit Product
@login_required
def edit_product(request, pk):

    product = get_object_or_404(
        Product,
        pk=pk,
        seller__user=request.user,
        is_active=True
    )

    if request.method == 'POST':

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product
        )

        if form.is_valid():

            with transaction.atomic():

                updated_product = form.save(commit=False)

                if updated_product.stock == 0:
                    updated_product.status = 'out_of_stock'

                elif updated_product.status != 'inactive':
                    updated_product.status = 'available'

                updated_product.save()
                form.save_m2m()

                for image in form.cleaned_data['images']:
                    ProductImage.objects.create(
                        product=updated_product,
                        image=image
                    )

            messages.success(
                request,
                "Product updated successfully!"
            )

            return redirect(
                'products:product_detail',
                pk=product.pk
            )

    else:
        form = ProductForm(instance=product)

    return render(request, 'products/edit_product.html', {
        'form': form,
        'product': product,
    })


# 7. Delete Product (Soft Delete)
@login_required
@require_POST
def delete_product(request, pk):

    product = get_object_or_404(
        Product,
        pk=pk,
        seller__user=request.user,
        is_active=True
    )

    product.is_active = False
    product.status = 'inactive'

    product.save(
        update_fields=['is_active', 'status', 'updated_at']
    )

    messages.success(
        request,
        "Product removed successfully!"
    )

    return redirect('products:product_list')


# 8. Categories
def categories(request):

    all_categories = Category.objects.filter(
        is_active=True
    ).annotate(
        product_count=Count(
            'products',
            filter=Q(
                products__is_active=True,
                products__status='available'
            ),
            distinct=True
        )
    )

    return render(request, 'products/categories.html', {
        'categories': all_categories,
    })


# 9. Search Products
def search_results(request):
    return _product_listing(request)

# 10. Add Product to Cart
@login_required
@require_POST
@transaction.atomic
def add_to_cart(request, pk):
    product = get_object_or_404(
        Product,
        pk=pk,
        is_active=True,
        status='available'
    )

    if product.stock < 1:
        messages.error(request, "This product is out of stock.")
        return redirect('products:product_detail', pk=pk)

    cart, created = Cart.objects.select_for_update().get_or_create(
        user=request.user
    )

    cart_item = CartItem.objects.filter(
        cart=cart,
        product=product
    ).first()

    if cart_item:
        if cart_item.quantity + 1 > product.stock:
            messages.warning(
                request,
                "You cannot add more than the available stock."
            )
        else:
            cart_item.quantity += 1
            cart_item.save()
            messages.success(request, "Cart quantity updated!")
    else:
        CartItem.objects.create(
            cart=cart,
            product=product,
            quantity=1
        )
        messages.success(request, "Product added to cart!")

    return redirect('products:cart')



# 11. View Cart
@login_required
def cart(request):
    cart_obj, created = Cart.objects.get_or_create(
        user=request.user
    )

    cart_items = list(
        cart_obj.items.select_related(
            'product',
            'product__seller',
            'product__seller__user'
        ).prefetch_related(
            'product__images'
        ).order_by('product__seller_id')
    )

    # Group cart items by seller
    seller_groups = {}

    for item in cart_items:
        seller = item.product.seller

        if seller.id not in seller_groups:
            seller_groups[seller.id] = {
                'seller': seller,
                'items': [],
                'total': 0,
            }

        seller_groups[seller.id]['items'].append(item)

        seller_groups[seller.id]['total'] += (
            item.product.price * item.quantity
        )

    return render(request, 'products/cart.html', {
        'cart': cart_obj,
        'seller_groups': seller_groups.values(),
    })

# 12. Update Cart Quantity
@login_required
@require_POST
def update_cart(request, item_id):
    cart_item = get_object_or_404(
        CartItem,
        pk=item_id,
        cart__user=request.user
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, "Invalid quantity.")
        return redirect('products:cart')

    if quantity < 1:
        messages.error(request, "Quantity must be at least 1.")

    elif not cart_item.product.is_active or cart_item.product.status != 'available':
        messages.error(request, "This product is no longer available.")

    elif quantity > cart_item.product.stock:
        messages.warning(
            request,
            f"Only {cart_item.product.stock} items are available."
        )

    else:
        cart_item.quantity = quantity
        cart_item.save()
        messages.success(request, "Cart updated successfully.")

    return redirect('products:cart')


# 13. Remove Product from Cart
@login_required
@require_POST
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(
        CartItem,
        pk=item_id,
        cart__user=request.user
    )

    cart_item.delete()

    messages.success(request, "Product removed from cart.")

    return redirect('products:cart')
