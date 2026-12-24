
from django.urls import path
from . import views

app_name = 'sellers'

urlpatterns = [
    path('become-seller/', views.become_seller, name='become_seller'),
    path('profile/<int:pk>/', views.seller_profile, name='seller_profile'),
    path('my-products/', views.my_products, name='my_products'),
    path('edit-profile/', views.edit_seller_profile, name='edit_seller_profile'),
]
