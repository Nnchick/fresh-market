"""URL маршруты REST API (синхронизация с приложением)."""
from django.urls import path
from . import api_views

app_name = 'api'

urlpatterns = [
    path('auth/register/', api_views.api_register),
    path('auth/login/', api_views.api_login),
    path('me/', api_views.api_me),
    path('products/', api_views.api_products),
    path('categories/', api_views.api_categories),
    path('cart/', api_views.api_cart),
    path('cart/add/', api_views.api_cart_add),
    path('cart/sync/', api_views.api_cart_sync),
    path('orders/', api_views.api_orders),
    path('orders/create/', api_views.api_order_create),
]
