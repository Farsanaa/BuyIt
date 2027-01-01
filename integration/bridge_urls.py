import json
from io import BytesIO
from django.http import FileResponse
from django.template.loader import render_to_string

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.urls import path, re_path, reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.static import serve
from moderation import register_controls
from portfolio import views as portfolio
from ai_features import listing, recommendations
from campus import home, save_product
from ratings import rate
from custom_orders import conversation, inbox
from product_comments import comment, reply_comment
from ai_features.search import search
from accounts.views import user_logout
from dashboard import admin_home, account_home, seller_dashboard, LABELS
from spotlight import choose_shop
from product_media import local_root, public_photo
from shop_profile import academic_step, edit_shop, edit_member
from handoff import views as handoff

EXPLORE = settings.HERE.parent / 'trial1'

def explore_styles(request):
    original = (EXPLORE / 'public/style.css').read_bytes()
    menus = (settings.HERE / 'static/stockout/menus.css').read_bytes()
    return HttpResponse(original + b'\n' + menus, content_type='text/css; charset=utf-8')


@never_cache
def landing(request):
    if request.user.is_authenticated:
        return home(request)
    page = (EXPLORE / 'public/index.html').read_bytes()
    dots = render_to_string('loading.html').encode('utf-8')
    return FileResponse(BytesIO(page.replace(b'<body>', b'<body>' + dots, 1)),
                        content_type='text/html; charset=utf-8')

@csrf_exempt
@require_POST
def state(request):
    # Explore's JS expects JSON via POST. Only read public sample listings.
    products = json.loads((EXPLORE / 'explore-products.json').read_text(encoding='utf-8'))
    return JsonResponse({'products': products, 'orders': [], 'user': None})

def logout(request):
    response = user_logout(request)
    return redirect('/') if request.method == 'POST' and response.status_code == 302 else response

def media(request, path):
    root = local_root(path)
    if root is None:
        url = public_photo(path)
        if url:
            return redirect(url)
    return serve(request, path, document_root=root or settings.MEDIA_ROOT)

class MarketplaceGate:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_template_response(self, request, response):
        if request.resolver_match.namespace == 'admin' and response.context_data:
            context = response.context_data
            for group in context.get('app_list', []):
                for item in group['models']:
                    item['name'] = LABELS.get(item['object_name'], item['name'])
            if context.get('cl'):
                opts = context['cl'].opts
                context['list_heading'] = LABELS.get(opts.object_name, opts.verbose_name_plural)
        return response

    def process_view(self, request, view, args, kwargs):
        name = request.resolver_match.view_name
        if request.user.is_authenticated and name in ('products:product_detail', 'products:add_to_cart'):
            response = view(request, *args, **kwargs)
            if name == 'products:product_detail' and request.method == 'GET' and response.status_code == 200:
                recommendations.record(request.user, kwargs['pk'], 'view')
            elif name == 'products:add_to_cart' and response.status_code == 302:
                from django.contrib import messages
                notices = messages.get_messages(request)
                if notices.level <= messages.SUCCESS:
                    latest = list(notices)
                    notices.used = False
                    if latest and latest[-1].level == messages.SUCCESS:
                        recommendations.record(request.user, kwargs['pk'], 'cart')
            return response
        if name == 'sellers:become_seller' and request.method=='POST' and request.user.is_authenticated:
            destination = {'work':'add_work','product':'products:add_product'}.get(request.GET.get('start'))
            if destination:
                response = view(request,*args,**kwargs)
                if response.status_code==302 and response.url == reverse('sellers:my_products'):
                    return redirect(destination)
                return response
        # Existing gateway clients post action=start/verify. Keep their
        # authenticated, signed payment path separate from campus handoffs.
        if name == 'payments:payment' and not settings.DEMO and 'action' in request.POST:
            return view(request, *args, **kwargs)
        checkout_view = {'orders:checkout':handoff.checkout,'orders:cancel_order':handoff.cancel,
                         'payments:payment':handoff.payment}.get(request.resolver_match.view_name)
        if checkout_view:
            return checkout_view(request,**kwargs)
        if request.resolver_match.url_name == 'student_academic':
            return academic_step(request)
        if request.resolver_match.view_name == 'edit_profile':
            return edit_member(request)
        if request.resolver_match.view_name == 'sellers:edit_seller_profile':
            return edit_shop(request)
        # Razorpay authenticates callbacks using the signed body in its own view.
        if (request.resolver_match.namespace in ('products','orders','sellers','payments')
                and name != 'payments:razorpay_webhook' and not request.user.is_authenticated):
            return redirect('login')
        if request.resolver_match.view_name in ('products:add_product','products:edit_product'):
            return listing.editor(request, **kwargs)
        if request.resolver_match.view_name in ('products:product_list', 'products:search_results'):
            return search(request)

# Configure the integration admin before Django builds its model URL patterns.
register_controls()
from marketplace.urls import urlpatterns as buyit_urls

urlpatterns = [
    path('works/add/',portfolio.create,name='add_work'),
    path('works/<int:pk>/react/',portfolio.react,name='react_work'),
    path('works/<int:pk>/delete/',portfolio.delete_work,name='delete_work'),
    path('sellers/<int:seller_id>/works/',portfolio.gallery,name='seller_works'),
    path('sellers/<int:seller_id>/works/<int:pk>/',portfolio.gallery,name='view_work'),
    path('recommendations/settings/', recommendations.preferences, name='pick_preferences'),
    path('listing/suggest/', listing.analyse, name='analyse_photo'),
    path('orders/<int:pk>/receipt/', handoff.receipt, name='receipt'),
    path('orders/<int:pk>/delivery.png', handoff.qr, name='delivery_qr'),
    path('orders/<int:pk>/scan/', handoff.scan, name='scan_order'),
    path('admin/', admin_home),
    path('admin/spotlight/', choose_shop, name='choose_shop'),
    path('accounts/dashboard/', account_home),
    path('accounts/seller-dashboard/', seller_dashboard, name='seller_dashboard'),
    path('accounts/saved/<int:pk>/', save_product, name='save_product'),
    path('accounts/rate/<int:pk>/', rate, name='rate_product'),
    path('accounts/messages/', inbox, name='custom_inbox'),
    path('product/<int:pk>/comments/', comment, name='post_comment'),
    path('product/<int:pk>/comments/<int:comment_id>/reply/', reply_comment, name='reply_comment'),
    path('product/<int:pk>/comments/<int:comment_id>/delete/', comment, name='delete_comment'),
    path('accounts/messages/<int:pk>/<int:buyer>/', conversation, name='conversation'),
    path('style.css', explore_styles),
    path('', landing),
    path('index.html', lambda request: redirect('/')),
    path('signin.html', lambda request: redirect('login')),
    path('state', state),
    path('accounts/logout/', logout),
    re_path(r'^(?P<path>app\.js|style\.css|signin\.css|lime\.css|font\.woff2|[\w-]+\.webp)$', serve,
            {'document_root': EXPLORE / 'public'}),
    path('media/<path:path>', media),
    *buyit_urls,
]

