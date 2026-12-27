
from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('my-orders/', views.my_orders, name='my_orders'),
    path('order/<int:pk>/', views.order_detail, name='order_detail'),
    path('create/<int:seller_id>/', views.create_order, name='create_order'),
    path('buy-now/<int:product_id>/', views.buy_now, name='buy_now'),
    path('checkout/<int:order_id>/', views.checkout, name='checkout'),
    path('cancel/<int:pk>/', views.cancel_order, name='cancel_order'),
]
