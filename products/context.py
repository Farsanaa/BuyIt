from django.conf import settings
from .models import Product


def storefront(request):
    match = request.resolver_match
    if not match or match.namespace != "products" or settings.ROOT_URLCONF == "bridge_urls":
        return {}
    items = Product.objects.filter(
        is_active=True, status="available", seller__is_active=True
    ).prefetch_related("images").order_by("-created_at")
    if request.user.is_authenticated:
        return {"cart_data": [], "offer": items.first()}
    inventory = []
    for item in items:
        photo = next(iter(item.images.all()), None)
        inventory.append({"id": item.pk, "name": item.name, "price": str(item.price),
                          "image": photo.image.url if photo and photo.image else ""})
    return {"cart_data": inventory, "offer": items[0] if items else None}
