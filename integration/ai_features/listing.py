from io import BytesIO
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from PIL import Image, ImageOps
from pathlib import Path
from accounts.views import check_current_user_eligibility
from products.forms import ProductForm
from products.models import Product, ProductImage
from sellers.models import SellerProfile
from catalog import category_tree, product_choices
from . import service
from .models import ProductTags


def photo(file):
    if not file or file.size > 5 * 1024 * 1024:
        raise ValueError
    try:
        with Image.open(file, formats=['JPEG','PNG','WEBP']) as img:
            if img.width * img.height > 16000000 or getattr(img, 'is_animated', False):
                raise ValueError
            extensions = {'JPEG':('.jpeg','.jpg','.jfif'), 'PNG':('.png',), 'WEBP':('.webp',)}
            if (Image.MIME[img.format] != file.content_type or
                    Path(file.name).suffix.lower() not in extensions[img.format]):
                raise ValueError
            img.verify()
        file.seek(0)
        with Image.open(file) as img:
            img.thumbnail((1024,1024))
            output = BytesIO()
            ImageOps.exif_transpose(img).convert('RGB').save(output, 'JPEG', quality=88)
            return output.getvalue()
    except (OSError, SyntaxError, Image.DecompressionBombError, KeyError, EOFError):
        raise ValueError from None
    finally:
        file.seek(0)


class ListingForm(ProductForm):
    tags = forms.CharField(label='Search tags', required=False, max_length=500,
        widget=forms.TextInput(attrs={'placeholder':'Cherry, charm, keychain'}))

    def clean_tags(self):
        tags = list(dict.fromkeys(t.strip().lower() for t in self.cleaned_data['tags'].split(',') if t.strip()))
        if len(tags) > 10 or any(len(t)>40 or not t.isprintable() or '<' in t or '>' in t for t in tags):
            raise forms.ValidationError('Use up to 10 plain text tags of 40 characters each.')
        return ', '.join(tags)


@login_required(login_url='login')
def editor(request, pk=None):
    seller = SellerProfile.objects.filter(user=request.user, is_active=True).first()
    if not seller:
        messages.warning(request, 'Create an active shop before listing products.')
        return redirect('products:home')
    item = get_object_or_404(Product, pk=pk, seller=seller, is_active=True) if pk else None
    initial = {'tags': ProductTags.objects.filter(product=item).values_list('terms', flat=True).first()} if item else {}
    if request.method == 'POST':
        product_choices(request)
    form = ListingForm(request.POST if request.method == 'POST' else None, request.FILES or None,
                       instance=item, initial=initial)
    if form.is_valid():
        files = request.FILES.getlist('images')
        try:
            for file in files:
                photo(file)
        except ValueError:
            form.add_error(None, 'Choose valid JPG, PNG or WebP photos up to 5 MB and 16 megapixels each.')
        else:
            with transaction.atomic():
                obj = form.save(commit=False)
                obj.seller = seller
                if not obj.stock:
                    obj.status = 'out_of_stock'
                elif obj.status != 'inactive':
                    obj.status = 'available'
                obj.save()
                form.save_m2m()
                if 'tags' in request.POST:
                    ProductTags.objects.update_or_create(product=obj, defaults={'terms':form.cleaned_data['tags']})
                for file in files:
                    ProductImage.objects.create(product=obj, image=file)
            messages.success(request, 'Product updated successfully!' if pk else 'Product added successfully!')
            return redirect('products:product_detail', pk=obj.pk)
    return render(request, 'products/edit_product.html' if pk else 'products/add_product.html',
                  {'form':form, 'product':item})


def comparable_prices(category, name, tags):
    from django.db.models import Q
    matches = Q()
    for term in set(name.lower().split() + [t.lower() for t in tags]):
        if len(term) >= 4 and term not in {'with','handmade','gift','cute','small','large','pink','blue','green'}:
            matches |= Q(name__icontains=term) | Q(search_tags__terms__icontains=term)
    if not matches:
        return None
    rows = list(Product.objects.filter(matches, categories=category, is_active=True, status='available',
        stock__gt=0, seller__is_active=True, seller__user__is_active=True).order_by('-created_at')
        .values_list('price','seller_id')[:80])
    if len(rows) < 4 or len({s for _,s in rows}) < 2:
        return None
    prices = sorted(p for p,_ in rows)
    offset = len(rows)//4
    low, high = prices[offset], prices[-1-offset]
    if high > low * 3:
        return None
    return f'₹{low}–₹{high} based on {len(rows)} similar listings.'


@login_required(login_url='login')
@require_POST
def analyse(request):
    if not check_current_user_eligibility(request) or not SellerProfile.objects.filter(
            user=request.user, is_active=True).exists():
        return JsonResponse({'error':'An active shop is required.'}, status=403)
    try:
        image = photo(request.FILES.get('image'))
    except ValueError:
        return JsonResponse({'error':'Choose a JPG, PNG or WebP up to 5 MB and 16 megapixels.'}, status=400)
    work = request.POST.get("purpose") == "work"
    options, roots = {}, {}
    for root, children in (() if work else category_tree().values()):
        for cat in [root, *children]:
            options[cat.pk] = cat.name
            roots[cat.pk] = root.pk
    try:
        data = service.suggest(request.user.pk, options, image=image, refresh=request.POST.get('refresh')=='1', work=work)
    except service.Limited:
        return JsonResponse({'error':'Generation limit reached. Try again in a minute.'}, status=429)
    except service.Unavailable:
        return JsonResponse({'error':'No suggestions available. Try again later or enter details manually.'}, status=503)
    if work:
        return JsonResponse(data)
    key = data['category']
    return JsonResponse({**data, 'root':roots[key],
        'price':comparable_prices(key, data['name'], data['tags']) or 'Not enough similar listings to suggest a price.'})
