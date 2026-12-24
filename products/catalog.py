"""Read-only sample data matching the product templates until listings exist."""
from django.http import Http404
from django.shortcuts import render
from django.templatetags.static import static


def sample(pk, name, category, price, seller, art, description):
    return {
        "pk": pk, "name": name, "price": price, "description": description,
        "seller": {"user": {"username": seller}},
        "categories": {"first": {"name": category}},
        "images": {"first": {"image": {"url": static(f"products/{art}")}}},
    }


PRODUCTS = [
    sample(1, "Daisy canvas tote", "Accessories", 349, "Mira Studio", "tote.svg",
           "A roomy cotton tote with a hand-painted daisy and long shoulder straps."),
    sample(2, "Hills at dusk", "Art & prints", 199, "Ink & Ivy", "print.svg",
           "An A4 print of rolling hills at sunset, illustrated in warm earthy tones."),
    sample(3, "Sage check journal", "Stationery", 249, "Paper Club", "book.svg",
           "A spiral-bound A5 journal with a green check cover and blank pages."),
    sample(4, "Sunrise mug", "Pottery", 399, "Clay Room", "sunrise.jpg",
           "A rounded ceramic mug with a hand-painted sun and a terracotta handle."),
    sample(5, "Crochet daisies", "Crafts", 499, "Loop Studio", "flowers.jpg",
           "A hand-crocheted bouquet of cream daisies wrapped in kraft paper."),
    sample(6, "Double chocolate cookies", "Bakeries", 249, "Butter & Crumb", "cookies.jpg",
           "Four soft chocolate cookies baked with dark chocolate chunks."),
    sample(7, "Pressed flower coasters", "Resin art", 379, "Petal Works", "resin.jpg",
           "A pair of clear resin coasters with pressed flowers and flecks of gold."),
]
FEATURED = [PRODUCTS[4], PRODUCTS[5], PRODUCTS[6], PRODUCTS[3]]
CATEGORIES = [
    {"id": item["pk"], "name": item["categories"]["first"]["name"], "icon": icon}
    for item, icon in zip(FEATURED + PRODUCTS[:3], ["✿", "♨", "◇", "☕", "♡", "▧", "✎"])
]


def _sidebar_categories():
    return CATEGORIES


def home(request):
    prices = [item["price"] for item in PRODUCTS]
    sellers = {item["seller"]["user"]["username"] for item in PRODUCTS}
    return render(request, "products/home.html", {
        "categories": CATEGORIES,
        "sidebar_categories": _sidebar_categories()[:5],
        "featured_products": FEATURED,
        "products": PRODUCTS,
        "stats": {
            "total_products": len(PRODUCTS),
            "total_categories": len(CATEGORIES),
            "total_sellers": len(sellers),
            "min_price": min(prices),
            "max_price": max(prices),
            "avg_price": round(sum(prices) / len(prices)),
        },
        "demo": True,
    })


def categories(request):
    return render(request, "products/categories.html", {
        "categories": CATEGORIES,
        "sidebar_categories": _sidebar_categories()[:5],
    })


def product_list(request):
    query = request.GET.get("q", "").strip().casefold()
    category = request.GET.get("category")
    selected = next((c for c in CATEGORIES if str(c["id"]) == category), None)
    results = []
    for item in PRODUCTS:
        name = item["categories"]["first"]["name"]
        if selected and selected["name"] != name:
            continue
        fields = [item["name"], name, item["seller"]["user"]["username"], item["description"]]
        if query in " ".join(fields).casefold():
            results.append(item)
    sort = request.GET.get("sort")
    if sort == "price_low":
        results.sort(key=lambda item: item["price"])
    elif sort == "newest":
        results.reverse()
    return render(request, "products/product_list.html", {
        "categories": CATEGORIES,
        "sidebar_categories": _sidebar_categories()[:5],
        "products": results,
        "selected_category": selected,
        "demo": True,
    })


def product_detail(request, pk):
    product = next((item for item in PRODUCTS if item["pk"] == pk), None)
    if not product:
        raise Http404
    related = [item for item in PRODUCTS if item["pk"] != pk][:4]
    return render(request, "products/product_detail.html", {
        "product": product,
        "related_products": related,
        "sidebar_categories": _sidebar_categories()[:5],
        "demo": True,
    })

