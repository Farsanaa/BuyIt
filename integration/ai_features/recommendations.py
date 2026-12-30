from collections import Counter
from datetime import timedelta
from math import log1p
from heapq import nlargest
import re

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction, DatabaseError
from django.db.models import Count, Sum, Case, When
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.http import require_POST
from orders.models import OrderItem
from products.models import Product
from .models import Activity, Preference


def record(user, product, kind):
    # Optional discovery data must never prevent browsing or cart operations.
    try:
        with transaction.atomic():
            if Preference.objects.filter(user=user, enabled=False).exists():
                return
            if kind == 'view' and Activity.objects.filter(user=user, product_id=product, kind='view',
                    occurred__gt=timezone.now()-timedelta(minutes=5)).exists():
                return
            Activity.objects.create(user=user, product_id=product, kind=kind)
    except DatabaseError:
        return


@login_required(login_url='login')
@require_POST
@transaction.atomic
def preferences(request):
    action = request.POST.get('action')
    if action in ('enable','disable','clear'):
        pref, _ = Preference.objects.select_for_update().get_or_create(user=request.user)
        if action == 'clear':
            Activity.objects.filter(user=request.user).delete()
            messages.success(request,'Recommendation history cleared. Your orders and saved items are unchanged.')
        else:
            pref.enabled = action == 'enable'
            messages.success(request, 'Personalisation on.' if pref.enabled else 'Personalisation paused.')
        pref.since = timezone.now()
        pref.save()
    return redirect('/#picks')


def interests(user, now, pref):
    weights = Counter()
    if not pref.enabled:
        return weights
    since = max(pref.since or now-timedelta(days=180), now-timedelta(days=180))
    events = Activity.objects.filter(user=user, occurred__gte=since).order_by('-occurred')
    purchases = OrderItem.objects.filter(order__buyer=user,order__created_at__gte=since).exclude(
        order__status='cancelled').order_by('-order__created_at')
    for pk, kind, stamp in events.values_list('product_id','kind','occurred')[:160]:
        weights[pk] += {'view':1,'save':3,'cart':5}[kind] * .5**((now-stamp).days/14)
    for pk, stamp in purchases.values_list('product_id','order__created_at')[:60]:
        weights[pk] += 9 * .5**((now-stamp).days/40)
    return weights


def features(name, tags):
    return set(re.findall(r'\w{3,}', name.lower())) | {s.strip().lower() for s in (tags or '').split(',') if s.strip()}


def picks(user, available):
    now = timezone.now()
    pref = Preference.objects.filter(user=user).first() or Preference()
    weights = interests(user, now, pref)
    categories, terms = Counter(), Counter()
    fields = ('pk','name','search_tags__terms','categories__pk')
    seen = set()
    for pk,name,tags,cat in Product.objects.filter(pk__in=weights).values_list(*fields):
        weight = log1p(weights[pk])
        if cat:
            categories[cat] += weight
        if pk not in seen:
            terms.update({t:weight for t in features(name,tags)})
            seen.add(pk)
    public = available.filter(seller__is_active=True,seller__user__is_active=True)
    candidates = public.exclude(seller__user=user)
    def random_picks():
        pool = candidates if candidates.exists() else public
        items = pool.order_by('?').select_related('seller').prefetch_related('images')[:12]
        return list(items), False, pref.enabled

    if not (categories or terms):
        return random_picks()
    cutoff = now - timedelta(days=30)
    trending = dict(Activity.objects.filter(occurred__gte=cutoff).values('product_id').annotate(
        points=Sum(Case(When(kind='cart',then=5),When(kind='save',then=3),default=1))
        ).values_list('product_id','points'))
    for pk,n in OrderItem.objects.filter(order__created_at__gte=cutoff).exclude(
            order__status='cancelled').values('product_id').annotate(n=Count('pk')).values_list('product_id','n'):
        trending[pk] = trending.get(pk,0) + 9*n
    scores = {}
    matched = False
    for pk,name,tags,cat,created in candidates.values_list(*fields,'created_at').iterator(chunk_size=1000):
        if pk not in scores:
            score = sum(terms[t] for t in features(name,tags))
            matched |= score > 0
            score += .45 * log1p(trending.get(pk,0)) + .5**((now-created).days/10)
            scores[pk] = score
        matched |= categories[cat] > 0
        scores[pk] += 2 * categories[cat]
    if not matched:
        return random_picks()
    top = nlargest(12, scores, key=lambda i:(scores[i],i))
    products = candidates.filter(pk__in=top).select_related('seller').prefetch_related('images').in_bulk()
    result = [products[i] for i in top if i in products]
    if not result:
        return random_picks()
    return result, True, pref.enabled
