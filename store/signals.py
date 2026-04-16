"""Сигналы приложения store."""
from django.contrib.auth.signals import user_logged_in


def merge_cart_on_login(sender, request, **kwargs):
    """После входа — перенести корзину из сессии в корзину пользователя."""
    from .cart_helpers import merge_session_cart_into_user
    merge_session_cart_into_user(request)


def setup_signals():
    user_logged_in.connect(merge_cart_on_login)
