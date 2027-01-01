"""Signed-in marketplace. Use BuyIt's catalog, account checks and ordering models."""
from django.contrib.auth.decorators import login_required
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.core.paginator import Paginator
from django.db.models import Case, OuterRef, Q, Subquery, Sum, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.views import check_current_user_eligibility
from ai_features.recommendations import picks, record
from products.models import CartItem, Product
from sellers.models import SellerProfile
from spotlight import pinned_shop
from catalog import category_tree


@receiver(user_logged_in)
def welcome_after_login(sender, request, user, **kwargs):
    if request is not None:
        request.session['campus_welcome'] = True


# Initial catalog and legacy keyword matches for previously untagged items.
GROUPS = {
    'Bags': ['Tote bags', 'Sling bags', 'Pouches'],
    'Decor': ['Candles', 'Wall art', 'Room decor'],
    'Crafts': ['Hamper', 'Bouquet', 'Pipe cleaner art', 'Crochet'],
    'Mehandi': ['Nail cone', 'Hand cone'],
    'Bakers': ['Cake', 'Brownies', 'Biscuits'],
    'Accessories': ['Anti-tarnish', 'Necklaces', 'Other accessories'],
    'Artists': ['Mehandi artists', 'Makeup artists', 'Portrait artists'],
    'Dress': ['Kurtis', 'Dresses', 'Tops', 'Ethnic wear', 'Custom stitching'],
}
ALIASES = {
    'Bakers': ['Bakery', 'Baking'], 'Mehandi': ['Mehndi', 'Henna'],
    'Decor': ['Décor'], 'Pouches': ['Pouch'], 'Dresses': ['Dress'],
    'Anti-tarnish': ['Anti tarnish'], 'Mehandi artists': ['Mehndi artist', 'Henna artist'],
}


def navigation(request):
    match = request.resolver_match
    from shop_profile import academics, academic_fields, artwork
    if match and match.url_name == 'student_academic':
        return {'academic_fields':academic_fields(request.POST)}
    if not match or match.namespace == 'admin' or not request.user.is_authenticated:
        return {}
    name = match.url_name
    section = 'home'
    if name in ('profile', 'edit_profile', 'change_password','seller_dashboard'):
        section = 'profile'
    elif match.namespace in ('orders', 'payments'):
        section = 'orders'
    elif name in ('add_work','seller_works','view_work','become_seller', 'edit_seller_profile', 'my_products', 'add_product', 'edit_product'):
        section = 'sell'
    elif name == 'cart':
        section = 'cart'
    elif name in ('search_results', 'product_list', 'categories'):
        section = 'search'
    from custom_orders import unread
    detail = {}
    if name == 'profile':
        detail['academic'] = academics(request.user)
        shop = SellerProfile.objects.filter(user=request.user,is_active=True).first()
        if shop:
            sold = Product.objects.filter(order_items__order__seller=shop,
                order_items__order__status='delivered').annotate(
                units_sold=Sum('order_items__quantity')).prefetch_related('images').order_by('-units_sold','name')
            detail.update(my_shop=shop,artwork=artwork(shop),sold_products=sold)
    if name == 'my_products' and hasattr(request.user,'seller_profile'):
        detail['artwork'] = artwork(request.user.seller_profile)
    if name == 'seller_profile':
        detail = shop_context(request,match.kwargs['pk'])
    if name == 'product_detail':
        from handoff.models import Handoff
        from ratings import review_details
        from product_comments import comments_for
        detail = review_details(request.user, match.kwargs['pk'])
        detail['comments'] = comments_for(product=match.kwargs['pk'])
        detail['deliveries'] = Handoff.objects.filter(buyer_id=request.user.pk,
            order__buyer=request.user,order__items__product_id=match.kwargs['pk'],
            collected__isnull=True,order__status__in=['confirmed','preparing','ready_for_pickup','dispatched']
            ).select_related('order').distinct()
    return {
        **detail,
        'unread_notes': unread(request.user.pk),
        'updates': request.user.orders.select_related('seller').order_by('-updated_at')[:5],
        'active_section': section,
        'saved': request.session.get('campus_saved', []),
        'has_shop': SellerProfile.objects.filter(user=request.user,is_active=True).exists(),
        'cart_count': CartItem.objects.filter(cart__user=request.user).aggregate(n=Sum('quantity'))['n'],
    }


def listings():
    return Product.objects.filter(is_active=True, status='available', stock__gt=0)


def shop_context(request, pk):
    from product_comments import comments_for
    from shop_profile import academics, artwork
    shop = get_object_or_404(SellerProfile.objects.select_related('user'),pk=pk,is_active=True)
    from ratings import database
    from django.contrib.auth import get_user_model
    products = Product.objects.filter(seller_id=pk,is_active=True).exclude(status='inactive')
    ids = list(products.values_list('pk',flat=True))
    ratings = []
    with database() as db:
        for start in range(0,len(ids),500):
            batch = ids[start:start+500]
            marks = ','.join('?' for _ in batch)
            ratings.extend(db.execute(f'SELECT buyer,score FROM ratings WHERE product IN ({marks})',batch))
    authors = get_user_model().objects.filter(is_active=True).only('pk').in_bulk({r['buyer'] for r in ratings})
    scores = [r['score'] for r in ratings if r['buyer'] in authors]
    average = sum(scores)/len(scores) if scores else None
    available = products.filter(status='available',stock__gt=0).order_by('-created_at','-pk')
    choices = list(available.values_list('pk','name'))
    used = set(available.values_list('categories',flat=True))
    groups = {}
    for root, children in category_tree().values():
        members = {root.pk, *(c.pk for c in children)}
        if used & members:
            groups[str(root.pk)] = (root.name,members)
    selected = request.GET.get('category','')
    if selected in groups:
        available = available.filter(categories__in=groups[selected][1]).distinct()
    sorts = {'low':'price','high':'-price','name':'name','new':'-created_at'}
    sort = request.GET.get('sort','new')
    return dict(shop_listings=available.select_related('seller').prefetch_related('images').order_by(
                    sorts.get(sort,'-created_at'),'-pk'),shop_choices=choices,rating_count=len(scores),
                artwork=artwork(shop),academic=academics(shop.user),shop_comments=comments_for(shop=pk),
                shop_score=average,shop_categories=groups,shop_category=selected,shop_sort=sort)


def homepage_sections(page):
    available = listings().filter(seller__is_active=True, seller__user__is_active=True)
    # Prefer other products when the newest listings already appear in Picks.
    seen = [product.pk for product in page]
    deals = available.filter(price__lt=200).select_related('seller').prefetch_related(
        'images').order_by(Case(When(pk__in=seen, then=1), default=0), 'price', 'pk')[:16]
    from ratings import averages
    arrivals = list(available.select_related('seller').prefetch_related('images').order_by('-created_at','-pk')[:3])
    # Place the newest product in the middle, then rotate to the second newest.
    if len(arrivals) == 3:
        arrivals.insert(0, arrivals.pop())
    items = [*deals, *arrivals]
    scores = averages(list({p.pk for p in items}))
    for item in items:
        item.rating = scores.get(item.pk)
    # Pick just one available listing per shop to illustrate its storefront.
    latest = available.filter(seller_id=OuterRef('pk')).order_by('-created_at', '-pk')
    pin = pinned_shop()
    priority = Case(When(pk=pin, then=0), default=1)
    shops = SellerProfile.objects.annotate(feature_id=Subquery(latest.values('pk')[:1])).filter(
        feature_id__isnull=False).order_by(priority, '-feature_id').values('feature_id')[:6]
    features = available.filter(pk__in=Subquery(shops)).select_related(
        'seller', 'seller__user').prefetch_related('images').order_by(
            Case(When(seller_id=pin, then=0), default=1), '-pk')
    return {'arrivals': arrivals, 'deals': sorted(deals, key=lambda p: p.price), 'features': list(features)}


def named(label):
    condition = Q()
    for word in [label, *ALIASES.get(label, [])]:
        term = word.removesuffix('s') if word not in ('Dress', 'Accessories') else word
        condition |= Q(name__icontains=term) | Q(categories__name__icontains=term,
                                                   categories__is_active=True)
    return condition


@login_required(login_url='login')
@require_POST
def save_product(request, pk):
    if not check_current_user_eligibility(request):
        return JsonResponse({'error': 'Sign in again.'}, status=403)
    get_object_or_404(listings(), pk=pk)
    saved = set(request.session.get('campus_saved', []))
    if request.POST.get('save') == '1':
        if pk not in saved:
            record(request.user, pk, 'save')
        saved.add(pk)
    else:
        saved.discard(pk)
    request.session['campus_saved'] = sorted(saved)
    return JsonResponse({'saved': pk in saved})


@login_required(login_url='login')
def home(request):
    if not check_current_user_eligibility(request):
        return redirect('login')
    user = request.user
    saved = request.session.get('campus_saved', [])
    catalog = listings()
    menus = {'All': []}
    for category, children in category_tree().values():
        menus[category.name] = [child.name for child in children]
    menus['Saved'] = []
    current = request.GET.get('group', 'All')
    if current not in menus:
        current = 'All'
    sub = request.GET.get('sub')
    if sub not in menus[current]:
        sub = ''
    if current == 'Saved':
        catalog = catalog.filter(pk__in=saved)
    elif current != 'All':
        labels = [sub] if sub else [current, *menus[current]]
        condition = Q(categories__name__in=labels, categories__is_active=True)
        for label in labels:
            if label in GROUPS or any(label in items for items in GROUPS.values()):
                condition |= Q(categories__isnull=True) & named(label)
        catalog = catalog.filter(condition)
    sort = request.GET.get('sort','new')
    ordering = {'low':'price','high':'-price','az':'name'}.get(sort,'-created_at')
    band = request.GET.get('price','')
    if band == 'under':
        catalog = catalog.filter(price__lt=200)
    elif band == 'mid':
        catalog = catalog.filter(price__gte=200,price__lte=500)
    elif band == 'over':
        catalog = catalog.filter(price__gt=500)
    products = catalog.distinct().select_related('seller').prefetch_related('images').order_by(ordering, '-pk')
    if 'group' in request.GET:
        page = Paginator(products, 12).get_page(request.GET.get('page'))
        params = request.GET.copy()
        params.pop('page', None)
        return render(request,'campus/collection.html', {
            'menus':menus, 'current':current, 'sub':sub, 'children':menus[current],
            'page':page, 'sort':sort, 'band':band, 'params':params.urlencode(),
        })
    ranked, personalised, enabled = picks(user, catalog)
    page = Paginator(ranked, 12).get_page(1)
    pickup = user.orders.filter(Q(status='ready_for_pickup') |
                                Q(delivery__status='ready_for_pickup')).exclude(
        status__in=['cancelled', 'delivered']).select_related('delivery', 'seller').order_by('-updated_at').first()
    return render(request, 'campus/home.html', {
        'show_greeting': current == 'All' and page.number == 1 and request.session.pop('campus_welcome', False),
        'greeting': (user.full_name or user.user_id).split()[0],
        'menus': menus, 'current': current, 'sub': sub, 'saved': saved,
        'page': page, 'personalised':personalised, 'enabled':enabled,
        **(homepage_sections(page) if current == 'All' and page.number == 1 else {}),
        'pickup': pickup,
    })
