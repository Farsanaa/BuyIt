"""Store the optional homepage pin in the integration runtime, separate from BuyIt."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Exists, OuterRef
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from products.models import Product
from sellers.models import SellerProfile


def eligible_shops():
    listed = Product.objects.filter(seller_id=OuterRef('pk'), is_active=True,
                                    status='available', stock__gt=0)
    return SellerProfile.objects.filter(Exists(listed), is_active=True, user__is_active=True)


def pinned_shop():
    try:
        return int((settings.RUNTIME / 'spotlight').read_text(encoding='ascii'))
    except (FileNotFoundError, ValueError):
        return None


@admin.site.admin_view
@require_POST
def choose_shop(request):
    if not request.user.has_perm('sellers.change_sellerprofile'):
        raise PermissionDenied
    key = request.POST.get('shop')
    if key == 'auto':
        (settings.RUNTIME / 'spotlight').unlink(missing_ok=True)
        messages.success(request, 'Shop spotlight is back on automatic rotation.')
    else:
        shop = eligible_shops().filter(pk=int(key)).first() if (
            key and key.isascii() and key.isdecimal() and len(key) <= 18) else None
        if not shop:
            messages.error(request, 'Choose an active shop with an available product.')
        else:
            with NamedTemporaryFile(mode='w', dir=settings.RUNTIME, delete=False) as temp:
                temp.write(str(shop.pk))
            Path(temp.name).replace(settings.RUNTIME / 'spotlight')
            messages.success(request, f'{shop.shop_name} now appears first in Shop spotlight.')
    return redirect('admin:index')
