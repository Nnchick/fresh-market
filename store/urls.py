"""
URL-маршруты приложения store.
"""

from django.urls import path, re_path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views

app_name = 'store'

urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('search/autocomplete/', views.search_autocomplete, name='search_autocomplete'),
    path('set-city/', views.set_city_view, name='set_city'),
    path('about/', views.about_view, name='about'),
    path('support/', views.support_view, name='support'),
    path('delivery-payment/', views.delivery_payment_view, name='delivery_payment'),
    path('returns/', views.returns_policy_view, name='returns_policy'),
    path('privacy/', views.privacy_policy_view, name='privacy_policy'),
    path('terms/', views.terms_view, name='terms'),
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('news/', views.NewsListView.as_view(), name='news_list'),
    re_path(r'^news/(?P<slug>[\w\-]+)/$', views.NewsDetailView.as_view(), name='news_detail'),
    path('catalog/', views.CatalogView.as_view(), name='catalog'),
    re_path(r'^product/(?P<slug>[\w\-]+)/$', views.ProductDetailView.as_view(), name='product_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('cart/update-item/', views.update_cart_item, name='update_cart_item'),
    path('cart/mini-fragment/', views.mini_cart_fragment, name='mini_cart_fragment'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('favorites/', views.favorites_view, name='favorites'),
    path('favorites/clear/', views.clear_favorites, name='clear_favorites'),
    path('favorites/add/', views.add_to_favorites, name='add_to_favorites'),
    path('favorites/remove/<int:product_id>/', views.remove_from_favorites, name='remove_from_favorites'),
    path('callback/', views.callback_request, name='callback_request'),
    path('newsletter/subscribe/', views.newsletter_subscribe, name='newsletter_subscribe'),
    path('product/<int:product_id>/quick-view/', views.product_quick_view, name='product_quick_view'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('order/<int:order_id>/pay/card/', views.card_payment_view, name='card_payment'),
    path('order/<int:order_id>/receipt/', views.payment_receipt_view, name='payment_receipt'),
    path('order/<int:order_id>/pay/sbp/', views.sbp_payment_view, name='sbp_payment'),
    path('order/<int:order_id>/pay/sbp/status/', views.sbp_payment_status_view, name='sbp_payment_status'),
    path('pay/sbp/<int:order_id>/<str:token>/', views.sbp_mobile_pay_view, name='sbp_mobile_pay'),
    path('order/<int:order_id>/pay/sbp/confirm/', views.sbp_payment_confirm_view, name='sbp_payment_confirm'),
    path('order/<int:order_id>/pay/card/return/', views.card_payment_return_view, name='card_payment_return'),
    path('payments/yookassa/webhook/', views.yookassa_webhook_view, name='yookassa_webhook'),
    path('order/success/<int:order_id>/', views.order_success_view, name='order_success'),
    path('account/', views.AccountView.as_view(), name='account'),
    path('account/edit/', views.profile_edit_view, name='profile_edit'),
    path('account/order/<int:order_id>/cancel/', views.cancel_order_view, name='cancel_order'),
    path('account/order/<int:order_id>/repeat/', views.repeat_order_view, name='repeat_order'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(next_page='store:index'), name='logout'),
    path(
        'accounts/password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='store/password_reset_form.html',
            email_template_name='store/email/password_reset_email.txt',
            subject_template_name='store/email/password_reset_subject.txt',
            success_url=reverse_lazy('store:password_reset_done'),
        ),
        name='password_reset',
    ),
    path(
        'accounts/password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(template_name='store/password_reset_done.html'),
        name='password_reset_done',
    ),
    path(
        'accounts/reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='store/password_reset_confirm.html',
            success_url=reverse_lazy('store:password_reset_complete'),
        ),
        name='password_reset_confirm',
    ),
    path(
        'accounts/reset/done/',
        auth_views.PasswordResetCompleteView.as_view(template_name='store/password_reset_complete.html'),
        name='password_reset_complete',
    ),
]
