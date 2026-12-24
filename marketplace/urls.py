<<<<<<< HEAD
from django.urls import include, path

urlpatterns = [path("", include("products.urls"))]
=======

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # Accounts
    path('accounts/', include('accounts.urls')),

    # Products
    path('', include('products.urls')),

    # Sellers
    path('sellers/', include('sellers.urls')),

    # Orders
    path('orders/', include('orders.urls')),

    # Payments
    path('payments/', include('payments.urls')),
]
>>>>>>> 70fc03a4e3b5965d4d12912659a641fe0910d0de
