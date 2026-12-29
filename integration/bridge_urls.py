from contextlib import closing
import sqlite3

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import path, re_path
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.static import serve
from moderation import register_controls
from campus import category_results, home, save_product
from catalog import product_choices
from accounts.views import user_logout
from dashboard import admin_home, account_home, LABELS
from spotlight import choose_shop

EXPLORE = settings.HERE.parent / 'trial1'

@never_cache
def landing(request):
    if request.user.is_authenticated:
        return home(request)
    return serve(request, 'index.html', document_root=EXPLORE / 'public')

@csrf_exempt
@require_POST
def state(request):
    # Explore's JS expects JSON via POST. Only read public sample listings.
    uri = (EXPLORE / 'public_products.sqlite').as_uri() + '?mode=ro&immutable=1'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        products = [dict(row) for row in db.execute(
            'SELECT id,title,price,category,seller,campus FROM products ORDER BY id DESC')]
    return JsonResponse({'products': products, 'orders': [], 'user': None})

def logout(request):
    response = user_logout(request)
    return redirect('/') if request.method == 'POST' and response.status_code == 302 else response

def media(request, path):
    root = settings.MEDIA_ROOT
    if not (root / path).is_file():
        root = settings.BASE_DIR / 'media'
    return serve(request, path, document_root=root)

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
        if request.resolver_match.view_name == 'payments:razorpay_webhook':
            return None  # Public endpoint authenticates the raw body with its own signature.
        if request.resolver_match.namespace in ('products','orders','sellers','payments') and not request.user.is_authenticated:
            return redirect('login')
        if request.method == 'POST' and request.resolver_match.view_name in ('products:add_product','products:edit_product'):
            product_choices(request)
        if request.resolver_match.view_name in ('products:product_list', 'products:search_results'):
            key = request.GET.get('category', '')
            if key.isdecimal() and len(key) <= 18:
                return category_results(request)

# Configure the integration admin before Django builds its model URL patterns.
register_controls()
from marketplace.urls import urlpatterns as buyit_urls

urlpatterns = [
    path('admin/', admin_home),
    path('admin/spotlight/', choose_shop, name='choose_shop'),
    path('accounts/dashboard/', account_home),
    path('accounts/saved/<int:pk>/', save_product, name='save_product'),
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

