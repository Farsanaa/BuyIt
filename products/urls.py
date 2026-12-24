from django.urls import path

from . import catalog

app_name = "products"
urlpatterns = [
    path("", catalog.home, name="home"),
    path("categories/", catalog.categories, name="categories"),
    path("products/", catalog.product_list, name="product_list"),
    path("products/<int:pk>/", catalog.product_detail, name="product_detail"),
]
