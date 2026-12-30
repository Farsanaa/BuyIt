"""Integration dashboard driven by BuyIt's registered Django admin models."""
from datetime import timedelta
from decimal import Decimal

from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.contrib.admin.models import LogEntry
from django.core.paginator import Paginator
from django.db.models import Count, OuterRef, Q, Subquery, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from accounts.views import check_current_user_eligibility
from campus import home
from moderation import LOW_STOCK, stock_alerts
from orders.models import Order, OrderItem
from payments.models import Payment
from product_comments import comments_for
from products.models import Product
from spotlight import eligible_shops, pinned_shop

SECTIONS = {
    'accounts': ('Accounts', 'User StudentDetails TeacherDetails StaffDetails'),
    'products': ('Products', 'Product Category ProductImage Cart CartItem'),
    'orders': ('Orders', 'Order OrderItem Delivery'),
    'sellers': ('Sellers', 'SellerProfile'),
    'portfolio': ('Seller works', 'Work'),
    'payments': ('Payments', 'Payment'),
    'auth': ('Access control', 'Group'),
}
LABELS = {
    'StudentDetails': 'Student details', 'TeacherDetails': 'Teacher details',
    'StaffDetails': 'Staff details', 'Delivery': 'Deliveries', 'Category': 'Categories',
    'SellerProfile': 'Seller profiles',
}
METRICS = [('accounts.User','Users'), ('sellers.SellerProfile','Sellers'),
           ('products.Product','Products'), ('orders.Order','Orders')]


def sales_summary(request, seller=None):
    periods = (7, 30, 90)
    days = next((n for n in periods if str(n) == request.GET.get('days')), 30)
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    # BuyIt updates pending payments in place. Count one success per order,
    # using its update time as the closest available payment date.
    first = Payment.objects.filter(order_id=OuterRef('order_id'), status='success').order_by(
        'updated_at', 'pk').values('pk')[:1]
    payments = Payment.objects.filter(pk=Subquery(first), updated_at__date__range=(start, today)
                                      ).exclude(order__status='cancelled')
    if seller is not None:
        payments = payments.filter(order__seller=seller)
    daily = payments.annotate(day=TruncDate('updated_at')).values('day').annotate(
        revenue=Sum('amount'), sales=Count('pk')).order_by('day')
    step = 7 if days == 90 else 1
    bars = []
    for offset in range(0, days, step):
        date = start + timedelta(days=offset)
        bars.append({'start': date, 'end': min(today, date + timedelta(days=step-1)),
                     'sales': 0, 'revenue': Decimal(0)})
    for row in daily:
        bar = bars[(row['day'] - start).days // step]
        bar['revenue'] += row['revenue']
        bar['sales'] += row['sales']
    peak = max(bar['revenue'] for bar in bars)
    for bar in bars:
        bar['height'] = round(100 * bar['revenue'] / peak) if peak else 0
    revenue = sum(bar['revenue'] for bar in bars)
    count = sum(bar['sales'] for bar in bars)
    return {'periods': periods, 'days': days, 'start': start, 'end': today, 'bars': bars,
            'paid_orders':payments.values('order_id'),
            'revenue': revenue, 'count': count, 'average': revenue / count if count else 0}


@never_cache
@login_required(login_url='login')
def seller_dashboard(request):
    if not check_current_user_eligibility(request):
        return redirect('login')
    seller = getattr(request.user, 'seller_profile', None)
    if not seller or not seller.is_active:
        raise Http404
    sales = sales_summary(request, seller)
    orders = seller.received_orders.filter(created_at__date__range=(sales['start'],sales['end']))
    focus = request.GET.get('order','')
    if focus.isdecimal() and len(focus)<=18:
        orders = seller.received_orders.filter(pk=int(focus),handoff__isnull=False)
    else:
        focus = ''
    orders = orders.select_related('delivery','handoff__payment','buyer')
    counts = dict(orders.values('status').annotate(n=Count('pk')).values_list('status','n'))
    statuses = [(key,label,counts.get(key,0)) for key,label in Order.ORDER_STATUS]
    selected = request.GET.get('status','')
    if selected in dict(Order.ORDER_STATUS):
        orders = orders.filter(status=selected)
    else:
        selected = ''
    success = Payment.objects.filter(order_id=OuterRef('pk'),status='success').order_by('updated_at','pk')
    orders = orders.annotate(paid=Subquery(success.values('amount')[:1])).prefetch_related('items').order_by('-created_at','-pk')
    best = OrderItem.objects.filter(order_id__in=sales['paid_orders'],product__seller=seller).values(
        'product_id','product__name').annotate(units=Sum('quantity'),amount=Sum('subtotal')).order_by('-units','-amount')[:5]
    from portfolio.stats import work_stats
    works, totals = work_stats(seller)
    return render(request,'sellers/analytics.html',{
        'works':works.prefetch_related('photos'), 'counts':totals,
        'shop':seller,'sales':sales,'statuses':statuses,'selected':selected,'focus_order':focus,
        'comments':Paginator(comments_for(shop=seller.pk),6).get_page(request.GET.get('comments')),
        'total':sum(counts.values()),'delivered':counts.get('delivered',0),
        'orders':Paginator(orders,10).get_page(request.GET.get('page')),
        'best':best,'inventory':stock_alerts(seller.products.all()).order_by('stock','name'),
    })


def monitor(request, show_payments):
    orders = admin.site.get_model_admin(Order).get_queryset(request).select_related('buyer', 'seller')
    query = request.GET.get('q', '').strip()[:120]
    status = request.GET.get('status', '')
    payment = request.GET.get('payment', '') if show_payments else ''
    if query:
        orders = orders.filter(Q(order_number__icontains=query) | Q(buyer__full_name__icontains=query)
                               | Q(buyer__user_id__icontains=query) | Q(seller__shop_name__icontains=query))
    if status in dict(Order.ORDER_STATUS):
        orders = orders.filter(status=status)
    if show_payments:
        latest = Payment.objects.filter(order_id=OuterRef('pk')).order_by('-updated_at', '-pk')
        orders = orders.annotate(payment_state=Subquery(latest.values('status')[:1]))
        if payment == 'none':
            orders = orders.filter(payment_state__isnull=True)
        elif payment in dict(Payment.PAYMENT_STATUS):
            orders = orders.filter(payment_state=payment)
    page = Paginator(orders.order_by('-created_at', '-pk'), 5).get_page(request.GET.get('page'))
    return {'page': page, 'query': query, 'status': status, 'statuses': Order.ORDER_STATUS,
            'payment': payment, 'payments': Payment.PAYMENT_STATUS if show_payments else []}


@never_cache
def account_home(request):
    if admin.site.has_permission(request):
        if not check_current_user_eligibility(request):
            return redirect('login')
        return redirect('admin:index')
    return home(request)


@admin.site.admin_view
def admin_home(request):
    groups = admin.site.get_app_list(request)
    order = list(SECTIONS)
    groups.sort(key=lambda a: order.index(a['app_label']) if a['app_label'] in order else len(order))
    visible = {}
    for group in groups:
        group['title'], names = SECTIONS.get(group['app_label'], (group['name'], ''))
        keys = names.split()
        group['models'].sort(key=lambda m: keys.index(m['object_name']) if m['object_name'] in keys else len(keys))
        for item in group['models']:
            item['singular'] = item['model']._meta.verbose_name
            item['label'] = LABELS.get(item['object_name'], item['name'])
            if item['admin_url'] and (item['perms']['view'] or item['perms']['change']):
                visible[item['model']._meta.label] = item
    totals = []
    for key, title in METRICS:
        if key in visible:
            model = visible[key]
            count = admin.site.get_model_admin(model['model']).get_queryset(request).count()
            totals.append((title, count, model['admin_url'], key.split('.')[0]))
    recent = LogEntry.objects.filter(user_id=request.user.pk,
        content_type__model__in=[m['model']._meta.model_name for m in visible.values()]
    ).select_related('content_type').order_by('-action_time')
    actions = [entry for entry in recent[:10] if entry.content_type.model_class() in
               {m['model'] for m in visible.values()}][:5]
    context = {'groups': groups, 'totals': totals, 'actions': actions}
    if 'orders.Order' in visible:
        payments = 'payments.Payment' in visible
        context['monitor'] = monitor(request, payments)
        if payments:
            context['sales'] = sales_summary(request)
    if 'products.Product' in visible:
        alerts = stock_alerts(admin.site.get_model_admin(Product).get_queryset(request))
        context['inventory'] = {
            'threshold': LOW_STOCK, 'count': alerts.count(),
            'items': alerts.select_related('seller').order_by('stock', 'name')[:4],
        }
    if request.user.has_perm('sellers.change_sellerprofile'):
        shops = list(eligible_shops().only('shop_name').order_by('shop_name', 'pk'))
        selected = pinned_shop()
        context['spotlight'] = {'shops': shops, 'selected': selected,
                                'stale': selected and not any(s.pk == selected for s in shops)}
    return render(request, 'dashboard.html', context)

