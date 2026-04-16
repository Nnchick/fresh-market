"""
Контекстные процессоры для шаблонов.
"""

from decimal import Decimal
import math


def cart_context(request):
    """Добавляет корзину в контекст всех шаблонов (из БД для пользователя или из сессии)."""
    from .cart_helpers import get_cart_dict, set_cart_dict
    cart = get_cart_dict(request)
    cart_items = []
    cart_total = 0
    valid_cart = {}

    if cart:
        from .models import Product
        for product_id_str, qty in cart.items():
            try:
                product = Product.objects.get(id=int(product_id_str), is_available=True, stock__gt=0)
                price = product.get_price_with_discount()
                qty_float = float(qty)
                item_total = float(price) * qty_float
                cart_items.append({
                    'product': product,
                    'quantity': qty_float,
                    'price': float(price),
                    'total': item_total,
                })
                cart_total += item_total
                valid_cart[product_id_str] = str(qty)
            except (Product.DoesNotExist, ValueError):
                continue

        if len(valid_cart) != len(cart):
            set_cart_dict(request, valid_cart)

    cart_product_ids = [item['product'].id for item in cart_items]
    cart_count = len(cart_items)  # количество наименований, не сумма кол-ва

    from django.conf import settings
    city = request.session.get('city', 'essentuki')
    city_delivery = getattr(settings, 'CITY_DELIVERY', {})
    if city in city_delivery:
        cost, free_min = city_delivery[city]
        delivery_cost_val = float(cost)
        free_min_val = float(free_min)
    else:
        delivery_cost_val = float(getattr(settings, 'DELIVERY_COST', 250))
        free_min_val = float(getattr(settings, 'FREE_DELIVERY_MIN', 500))

    delivery_cost = Decimal('0')
    # Учитываем погрешности float, чтобы при сумме ~1000 не показывать платную доставку.
    epsilon = 0.01
    if cart_total > 0 and cart_total < (free_min_val - epsilon):
        delivery_cost = Decimal(str(delivery_cost_val))
    cart_total_with_delivery = float(cart_total) + float(delivery_cost)
    if cart_total > 0:
        remaining = max(0.0, free_min_val - float(cart_total) - epsilon)
        # Показываем пользователю целые рубли, без "ещё 0.23 ₽".
        amount_to_free_delivery = int(math.ceil(remaining))
    else:
        amount_to_free_delivery = 0

    return {
        'cart_items': cart_items,
        'cart_total': cart_total,
        'cart_delivery_cost': float(delivery_cost),
        'cart_total_with_delivery': cart_total_with_delivery,
        'cart_count': cart_count,
        'cart_product_ids': cart_product_ids,
        'free_delivery_min': free_min_val,
        'amount_to_free_delivery': amount_to_free_delivery,
    }


def favorites_context(request):
    """Добавляет избранное в контекст всех шаблонов."""
    fav_ids = request.session.get('favorites', [])
    if not isinstance(fav_ids, list):
        fav_ids = []
    fav_ids = [int(x) for x in fav_ids if str(x).isdigit()]
    favorite_products = []
    if fav_ids:
        from .models import Product
        favorite_products = list(
            Product.objects.filter(id__in=fav_ids, is_available=True).select_related('category')
        )
        # Сохраняем порядок как в fav_ids
        id_to_product = {p.id: p for p in favorite_products}
        favorite_products = [id_to_product[pid] for pid in fav_ids if pid in id_to_product]
        valid_ids = [p.id for p in favorite_products]
        if valid_ids != fav_ids:
            request.session['favorites'] = valid_ids
            request.session.modified = True

    return {
        'favorite_products': favorite_products,
        'favorite_product_ids': [p.id for p in favorite_products],
        'favorite_count': len(favorite_products),
    }


def recently_viewed_context(request):
    """История просмотров — последние 6 товаров."""
    ids = request.session.get('recently_viewed', [])
    if not isinstance(ids, list):
        ids = []
    ids = [int(x) for x in ids if str(x).isdigit()]
    recent = []
    if ids:
        from .models import Product
        seen = set()
        for pid in ids:
            if pid in seen:
                continue
            try:
                p = Product.objects.get(id=pid, is_available=True)
                recent.append(p)
                seen.add(pid)
                if len(recent) >= 6:
                    break
            except Product.DoesNotExist:
                pass
    return {'recently_viewed': recent}


def compare_context(request):
    """Список ID товаров в сравнении."""
    ids = request.session.get('compare', [])
    if not isinstance(ids, list):
        ids = []
    ids = [int(x) for x in ids if str(x).isdigit()]
    compare_products = []
    if ids:
        from .models import Product
        compare_products = list(Product.objects.filter(id__in=ids, is_available=True).select_related('category'))
        id_order = {pid: i for i, pid in enumerate(ids)}
        compare_products.sort(key=lambda p: id_order.get(p.id, 999))
    return {
        'compare_product_ids': [p.id for p in compare_products],
        'compare_products': compare_products,
        'compare_count': len(compare_products),
    }


# Города КМВ и соседние
CITIES = [
    ('essentuki', 'Ессентуки'),
    ('pyatigorsk', 'Пятигорск'),
    ('kislovodsk', 'Кисловодск'),
    ('zheleznovodsk', 'Железноводск'),
    ('mineralnye_vody', 'Минеральные Воды'),
    ('lermontov', 'Лермонтов'),
    ('georgievsk', 'Георгиевск'),
    ('stavropol', 'Ставрополь'),
]


def city_context(request):
    """Город доставки."""
    current = request.session.get('city', 'essentuki')
    cities_dict = dict(CITIES)
    if current not in cities_dict:
        current = 'essentuki'
        request.session['city'] = current
        request.session.modified = True
    return {
        'cities': CITIES,
        'current_city': current,
        'current_city_name': cities_dict.get(current, 'Ессентуки'),
    }
