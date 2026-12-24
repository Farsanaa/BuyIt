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
    sample(5, "Crochet daisies", "Crochet", 499, "Loop Studio", "flowers.jpg",
           "A hand-crocheted bouquet of cream daisies wrapped in kraft paper."),
    sample(6, "Double chocolate cookies", "Bakeries", 249, "Butter & Crumb", "cookies.jpg",
           "Four soft chocolate cookies baked with dark chocolate chunks."),
    sample(7, "Pressed flower coasters", "Crafts", 379, "Petal Works", "resin.jpg",
           "A pair of clear resin coasters with pressed flowers and flecks of gold."),
    sample(8, "Floral henna", "Henna", 299, "Mehndi by Noor", "henna.jpg",
           "A floral henna session on campus with a custom design for one hand."),
    sample(9, "Cherry bento cake", "Bakeries", 349, "Sugar Studio", "cake.jpg",
           "A vanilla mini cake with pink buttercream and fresh cherries."),
    sample(10, "Crochet teddy", "Crochet", 449, "Loop Studio", "bear.jpg",
           "A hand-stitched cotton teddy in tiny blue overalls."),
    sample(11, "Self-care hamper", "Hampers", 699, "Little Joys", "hamper.jpg",
           "A ribbon-wrapped gift box with chocolates, dried flowers and a candle."),
    sample(12, "Chocolate chip cookies", "Bakeries", 199, "Butter & Crumb", "cookie-banner.jpg",
           "Four chunky chocolate chip cookies baked by students. Campus offer price included."),
]
FEATURED = [PRODUCTS[i-1] for i in (8, 9, 7, 10, 11, 1, 6, 5, 4, 2)]
CATEGORIES = [
    {"id": pk, "name": PRODUCTS[pk-1]["categories"]["first"]["name"], "icon": icon}
    for pk, icon in [(8, "✿"), (6, "♨"), (7, "◇"), (5, "✂"), (11, "♡"),
                     (3, "✎"), (1, "♧"), (4, "☕"), (2, "▧")]
]


def storefront(request, template, context):
    context["offer"] = PRODUCTS[-1]
    context["cart_data"] = [
        {"id": item["pk"], "price": item["price"], "name": item["name"],
         "image": item["images"]["first"]["image"]["url"]}
        for item in PRODUCTS
    ]
    return render(request, template, context)


def home(request):
    return storefront(request, "products/home.html", {
        "categories": CATEGORIES,
        "products": FEATURED + [item for item in PRODUCTS if item not in FEATURED],
    })


def categories(request):
    return storefront(request, "products/categories.html", {
        "categories": CATEGORIES,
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
    return storefront(request, "products/product_list.html", {
        "categories": CATEGORIES,
        "products": results,
        "selected_category": selected,
        "demo": True,
    })


def product_detail(request, pk):
    product = next((item for item in PRODUCTS if item["pk"] == pk), None)
    if not product:
        raise Http404
    related = [item for item in PRODUCTS if item["pk"] != pk][:4]
    return storefront(request, "products/product_detail.html", {
        "product": product,
        "related_products": related,
        "demo": True,
    })

