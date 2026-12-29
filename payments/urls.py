
from django.urls import path
from . import views, razorpay

app_name = 'payments'

urlpatterns = [
    path('razorpay/webhook/', razorpay.webhook, name='razorpay_webhook'),
    path('payment/<int:order_id>/', views.payment, name='payment'),
    path('success/<int:order_id>/', views.payment_success, name='payment_success'),
    path('failed/<int:order_id>/', views.payment_failed, name='payment_failed'),
]
