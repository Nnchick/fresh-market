"""
Корзина: для авторизованных — из БД (UserCartItem), для гостей — из сессии.
Синхронизация сайт + приложение.
"""
from decimal import Decimal


def get_cart_dict(request):
    """Вернуть корзину как словарь {product_id: quantity_str}."""
    if request.user.is_authenticated:
        from .models import UserCartItem
        items = UserCartItem.objects.filter(user=request.user).select_related('product')
        return {
            str(item.product_id): str(item.quantity)
            for item in items
            if item.product.is_available and item.product.stock > 0
        }
    if not request.session.session_key:
        request.session.create()
    return request.session.get('cart', {})


def set_cart_dict(request, cart_dict):
    """Записать корзину. Для авторизованных — в UserCartItem, для гостей — в сессию."""
    cart_dict = {k: str(v) for k, v in cart_dict.items() if v and Decimal(str(v)) > 0}
    if request.user.is_authenticated:
        from .models import UserCartItem, Product
        UserCartItem.objects.filter(user=request.user).delete()
        for product_id_str, qty_str in cart_dict.items():
            try:
                product = Product.objects.get(id=int(product_id_str), is_available=True, stock__gt=0)
                qty = min(Decimal(qty_str), Decimal(product.stock))
                if qty > 0:
                    UserCartItem.objects.create(user=request.user, product=product, quantity=qty)
            except (ValueError, Product.DoesNotExist):
                continue
        return
    if not request.session.session_key:
        request.session.create()
    request.session['cart'] = cart_dict
    request.session.modified = True
    request.session.save()


def merge_session_cart_into_user(request):
    """При входе пользователя: перенести корзину из сессии в UserCartItem и очистить сессию."""
    if not hasattr(request, 'user') or not request.user.is_authenticated:
        return
    session_cart = request.session.get('cart', {})
    if not session_cart:
        return
    from .models import UserCartItem, Product
    for product_id_str, qty_str in session_cart.items():
        try:
            product = Product.objects.get(id=int(product_id_str), is_available=True, stock__gt=0)
            qty = min(Decimal(qty_str), Decimal(product.stock))
            if qty <= 0:
                continue
            item, _ = UserCartItem.objects.get_or_create(
                user=request.user, product=product,
                defaults={'quantity': qty}
            )
            if item.quantity != qty:
                item.quantity = min(item.quantity + qty, Decimal(product.stock))
                item.save(update_fields=['quantity'])
        except (ValueError, Product.DoesNotExist):
            continue
    request.session['cart'] = {}
    request.session.modified = True
    request.session.save()
