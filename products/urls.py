<<<<<<< HEAD
from django.urls import path

from . import catalog

app_name = "products"
urlpatterns = [
    path("", catalog.home, name="home"),
    path("categories/", catalog.categories, name="categories"),
    path("products/", catalog.product_list, name="product_list"),
    path("products/<int:pk>/", catalog.product_detail, name="product_detail"),
=======

from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('add/', views.add_product, name='add_product'),
    path('edit/<int:pk>/', views.edit_product, name='edit_product'),
    path('delete/<int:pk>/', views.delete_product, name='delete_product'),
    path('categories/', views.categories, name='categories'),
    path('search/', views.search_results, name='search_results'),
>>>>>>> 70fc03a4e3b5965d4d12912659a641fe0910d0de
]
