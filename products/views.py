
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.db import transaction

from .models import Product, Category, ProductImage
from .forms import ProductForm
from sellers.models import SellerProfile


# 1. Home Page
def home(request):
    products = Product.objects.filter(
        is_active=True,
        status='available'
    ).select_related('seller').prefetch_related(
        'images', 'categories'
    ).order_by('-created_at')[:8]

    categories = Category.objects.filter(is_active=True)

    return render(request, 'products/home.html', {
        'products': products,
        'categories': categories,
    })


# 2. Product List
def product_list(request):
    products = Product.objects.filter(
        is_active=True
    ).exclude(
        status='inactive'
    ).select_related(
        'seller'
    ).prefetch_related(
        'images', 'categories'
    ).order_by('-created_at')

    return render(request, 'products/product_list.html', {
        'products': products,
    })


# 3. Product Details
def product_detail(request, pk):
    product = get_object_or_404(
        Product.objects.select_related('seller').prefetch_related(
            'images', 'categories'
        ).filter(
            is_active=True
        ).exclude(status='inactive'),
        pk=pk
    )

    related_products = Product.objects.filter(
        seller=product.seller,
        is_active=True,
        status='available'
    ).exclude(
        pk=product.pk
    ).prefetch_related('images')[:4]

    return render(request, 'products/product_detail.html', {
        'product': product,
        'related_products': related_products,
    })


# 4. Add Product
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
        return redirect('products:home')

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

                for image in request.FILES.getlist('images'):
                    ProductImage.objects.create(
                        product=product,
                        image=image
                    )

            messages.success(request, "Product added successfully!")

            return redirect(
                'products:product_detail',
                pk=product.pk
            )

    else:
        form = ProductForm()

    return render(request, 'products/add_product.html', {
        'form': form,
    })


# 5. Edit Product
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

                for image in request.FILES.getlist('images'):
                    ProductImage.objects.create(
                        product=updated_product,
                        image=image
                    )

            messages.success(request, "Product updated successfully!")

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


# 6. Delete Product (Soft Delete)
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
    product.save(update_fields=['is_active', 'status', 'updated_at'])

    messages.success(request, "Product removed successfully!")

    return redirect('products:product_list')


# 7. Categories
def categories(request):
    all_categories = Category.objects.filter(is_active=True)

    return render(request, 'products/categories.html', {
        'categories': all_categories,
    })


# 8. Search Products
def search_results(request):
    query = request.GET.get('q', '').strip()

    products = Product.objects.filter(
        is_active=True,
        status='available'
    )

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(categories__name__icontains=query)
        ).distinct()

    products = products.select_related(
        'seller'
    ).prefetch_related(
        'images', 'categories'
    ).order_by('-created_at')

    return render(request, 'products/search_results.html', {
        'products': products,
        'query': query,
    })
