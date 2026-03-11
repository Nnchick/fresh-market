"""
URL-маршруты приложения store.
"""

from django.urls import path, re_path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'store'

urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('search/autocomplete/', views.search_autocomplete, name='search_autocomplete'),
    path('set-city/', views.set_city_view, name='set_city'),
    path('about/', views.about_view, name='about'),
    path('news/', views.NewsListView.as_view(), name='news_list'),
    re_path(r'^news/(?P<slug>[\w\-]+)/$', views.NewsDetailView.as_view(), name='news_detail'),
    path('catalog/', views.CatalogView.as_view(), name='catalog'),
    re_path(r'^product/(?P<slug>[\w\-]+)/$', views.ProductDetailView.as_view(), name='product_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('cart/update-item/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('favorites/', views.favorites_view, name='favorites'),
    path('favorites/add/', views.add_to_favorites, name='add_to_favorites'),
    path('favorites/remove/<int:product_id>/', views.remove_from_favorites, name='remove_from_favorites'),
    path('callback/', views.callback_request, name='callback_request'),
    path('newsletter/subscribe/', views.newsletter_subscribe, name='newsletter_subscribe'),
    path('product/<int:product_id>/quick-view/', views.product_quick_view, name='product_quick_view'),
    path('compare/', views.compare_view, name='compare'),
    path('compare/add/<int:product_id>/', views.add_to_compare, name='add_to_compare'),
    path('compare/remove/<int:product_id>/', views.remove_from_compare, name='remove_from_compare'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('order/success/<int:order_id>/', views.order_success_view, name='order_success'),
    path('account/', views.AccountView.as_view(), name='account'),
    path('account/edit/', views.profile_edit_view, name='profile_edit'),
    path('account/order/<int:order_id>/repeat/', views.repeat_order_view, name='repeat_order'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('accounts/login/', auth_views.LoginView.as_view(template_name='store/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
]
