import re
from decimal import Decimal
from django.core.paginator import Paginator
from django.db.models import Q, Case, When, Value, Exists, OuterRef
from django.shortcuts import render
from products.models import Product, Category
from catalog import category_tree
from . import service

STOP = set('please show find want need something anything for me my a an the from and to college students student friend in of on with only price prices rs rupees inr affordable cheapest cheap low high first newest sort by gifts gift birthday cute handmade products product items item'.split())
MONEY = r'(?:₹|rs\.?|inr)?\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)\s*(k\b)?'
RANGE = re.compile(r'(?:between\s+|from\s+)?'+MONEY+r'\s*(?:to|and|[-–])\s*'+MONEY, re.I)
BOUND = re.compile(r'(under|below|less than|up to|upto|within|at most|max(?:imum)?|budget(?: of)?|above|over|more than|at least|min(?:imum)?|<=|>=|<|>)\s*'+MONEY, re.I)
SUFFIX = re.compile(MONEY+r'\s*(?:rupees|rs)?\s*(?:or |and )?(less|below|under|above|more|max)\b', re.I)
PRIVATE = re.compile(r'@|https?://|\d{6}|(?:\d[\s./-]*){8}|\b(?:phone|email|admission|dob|birthdate|roll|payment|card|upi|password|address|account|contact|mobile|pin|cvv|otp)\b', re.I)
SORT = {'price_low':'price', 'price_high':'-price', 'newest':'-created_at', 'relevance':'-score'}


def amount(value, k):
    return Decimal(value.replace(',','')) * (1000 if k else 1)


def budgets(query):
    limits = []
    def interval(m):
        a,k,b,l = m.groups()
        limits.extend([('gte',amount(a,k)),('lte',amount(b,l))])
        return ' '
    def bound(m):
        op, number, k = m.groups()
        op = op.lower()
        lookup = ('gt' if op in ('above','over','more than','>') else
                  'gte' if op in ('min','minimum','at least','>=') else
                  'lt' if op in ('under','below','less than','<') else 'lte')
        limits.append((lookup,amount(number,k)))
        return ' '
    def suffix(m):
        number,k,op = m.groups()
        limits.append(('gte' if op.lower() in ('above','more') else 'lte',amount(number,k)))
        return ' '
    remaining = SUFFIX.sub(suffix, BOUND.sub(bound, RANGE.sub(interval,query)))
    return limits, remaining


def search(request):
    query = ' '.join(request.GET.get('q','').split())
    tree = category_tree()
    cats = {c.pk:c for root, children in tree.values() for c in [root,*children]}
    ids = {i:c.name for i,c in cats.items()}
    key = request.GET.get('subcategory') or request.GET.get('category','')
    selected = cats.get(int(key)) if key.isdecimal() and len(key)<=18 else None
    products = Product.objects.filter(is_active=True, status='available', stock__gt=0,
                                      seller__is_active=True, seller__user__is_active=True)
    if selected:
        products = products.filter(categories__in=[selected,*tree.get(selected.pk,(None,[]))[1]])
    limits, remaining = budgets(query[:200])
    words = re.findall(r'[\w-]+', remaining.lower())
    direct = [w for w in words if w not in STOP and len(w)>1][:7]
    preferences = set(words)
    extras = []
    if preferences & {'birthday','gifts','gift'}:
        extras += ['gift','bouquet','charm','keychain','cake','hamper','scrapbook']
    if 'handmade' in preferences:
        extras += ['handmade','crochet','craft','resin']
    if 'accessories' in preferences:
        extras += ['necklace','earring','bracelet']
    smart = None
    preview = request.GET.get('preview') == '1'
    # Keep contact data, mixed student IDs and date-like strings on this server.
    sensitive = PRIVATE.search(query) or re.search(
        r'\b(?:[a-z]+\d{2,}[a-z\d]*|\d{2,}[a-z]{2,}[\da-z]*)\b|\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}', query, re.I)
    if query and len(query)<=200 and not preview and not sensitive:
        try:
            smart = service.suggest(request.user.pk, ids, query=query)
        except service.Unavailable:
            pass
    filters = []
    score = Value(0)
    if smart:
        extras = smart['keywords'] + smart['tags'] + smart['related'] + extras
        if not limits:
            for key,op in [('minimum','gte'),('maximum','lte')]:
                if smart[key] is not None and re.search(r'\d',query):
                    limits.append((op,Decimal(str(smart[key]))))
        matches = set(smart['categories'])
        for i in smart['categories']:
            filters.append(ids[i])
            matches.update(c.pk for c in tree.get(i,(None,[]))[1])
        if matches:
            score += Case(When(Exists(Category.objects.filter(products=OuterRef('pk'),pk__in=matches)),then=4),default=0)
    for op, price in limits:
        products = products.filter(**{'price__'+op:price})
        filters.append({'gte':'From','gt':'Above','lt':'Under','lte':'Up to'}[op]+f' ₹{price}')
    terms = list(dict.fromkeys(direct + extras))[:14]
    for word in terms:
        term = word[:-1] if word.endswith('s') and len(word)>4 and not word.endswith(('ss','ies')) else word
        cat = Category.objects.filter(products=OuterRef('pk'), is_active=True, name__icontains=term)
        score += Case(When(name__icontains=term,then=6),
                      When(search_tags__terms__icontains=term,then=5),
                      When(Exists(cat),then=3), When(description__icontains=term,then=2),
                      default=0) * (2 if word in direct else 1)
    products = products.annotate(score=score)
    if terms or (smart and smart['categories']):
        products = products.filter(score__gt=0)
    elif query and not limits and not preferences.intersection({'affordable','cheap','cheapest','newest'}):
        products = products.filter(name__icontains=query)
    sort = request.GET.get('sort')
    if sort not in SORT:
        sort = smart['sort'] if smart else 'relevance'
        if sort == 'relevance' and preferences.intersection({'affordable','cheap','cheapest'}):
            sort = 'price_low'
    products = products.distinct().select_related('seller').prefetch_related('images').order_by(
        SORT[sort], '-score','-created_at','-pk')
    if len(query)>200:
        products = products.none()
    page = Paginator(products,12).get_page(request.GET.get('page'))
    return render(request,'products/product_list.html',dict(
        query=query, selected_category=selected, products=page, page_obj=page, sort=sort,
        is_paginated=page.has_other_pages(), interpreted=filters, smart=bool(smart), preview=preview,
        too_long=len(query)>200))
