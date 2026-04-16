"""
REST API для синхронизации сайта и мобильного приложения.
Авторизация: Token (получить через POST /api/v1/auth/register/ или /api/v1/auth/login/).
"""
import json
from datetime import timedelta
from django.utils import timezone
from decimal import Decimal
from django.conf import settings
from django.contrib.auth import authenticate
from django.core.cache import cache
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Customer, Product, Category, Order, OrderItem, UserCartItem

def _rate_limit_exceeded(request, key_prefix: str, limit: int = 12, window_sec: int = 60) -> bool:
    """
    Простейший rate-limit (заглушка для диплома): N запросов в минуту на IP.
    Возвращает True, если лимит превышен.
    """
    ip = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() or request.META.get('REMOTE_ADDR', 'unknown')
    key = f'rl:{key_prefix}:{ip}'
    current = cache.get(key, 0)
    if current >= limit:
        return True
    if current == 0:
        cache.set(key, 1, timeout=window_sec)
    else:
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, current + 1, timeout=window_sec)
    return False


def _product_image_url(request, product):
    """Абсолютный URL изображения товара."""
    if product.image:
        return request.build_absolute_uri(product.image.url)
    return None


def _category_image_url(request, category):
    if category.image:
        return request.build_absolute_uri(category.image.url)
    return None


# --- Auth ---

@api_view(['POST'])
@permission_classes([AllowAny])
def api_register(request):
    """Регистрация. Body: { "email", "password", "first_name" }."""
    try:
        if _rate_limit_exceeded(request, 'api_register'):
            return Response(
                {'error': 'Слишком много попыток регистрации. Повторите позже или обратитесь в поддержку: FreshMarketKMV@yandex.ru, +7 909 750 85 71'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        data = request.data
        email = (data.get('email') or '').strip().lower()
        password = data.get('password') or ''
        first_name = (data.get('first_name') or '').strip() or email.split('@')[0]
        if not email or not password:
            return Response({'error': 'email и password обязательны'}, status=status.HTTP_400_BAD_REQUEST)
        if Customer.objects.filter(email=email).exists():
            return Response({'error': 'Этот email уже зарегистрирован'}, status=status.HTTP_400_BAD_REQUEST)
        username = email  # используем email как username
        user = Customer.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
        )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user': {
                'id': user.id,
                'email': user.email,
                'first_name': user.first_name or user.email,
            }
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def api_login(request):
    """Вход. Body: { "email" или "username", "password" }."""
    if _rate_limit_exceeded(request, 'api_login'):
        return Response(
            {'error': 'Слишком много попыток входа. Повторите позже или обратитесь в поддержку: FreshMarketKMV@yandex.ru, +7 909 750 85 71'},
            status=status.HTTP_429_TOO_MANY_REQUESTS
        )
    data = request.data
    email_or_username = (data.get('email') or data.get('username') or '').strip()
    password = data.get('password') or ''
    if not email_or_username or not password:
        return Response({'error': 'Введите email и пароль'}, status=status.HTTP_400_BAD_REQUEST)
    user = authenticate(request, username=email_or_username, password=password)
    if user is None:
        if Customer.objects.filter(email=email_or_username).exists():
            user = authenticate(request, username=Customer.objects.get(email=email_or_username).username, password=password)
    if user is None:
        return Response({'error': 'Неверный email или пароль'}, status=status.HTTP_401_UNAUTHORIZED)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({
        'token': token.key,
        'user': {
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name or user.email,
        }
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_me(request):
    """Текущий пользователь."""
    user = request.user
    return Response({
        'id': user.id,
        'email': user.email,
        'first_name': user.first_name or user.email,
    })


# --- Products & Categories (публичные, с полными URL картинок) ---

@api_view(['GET'])
@permission_classes([AllowAny])
def api_products(request):
    """Список товаров с URL изображений (как на сайте)."""
    products = Product.objects.filter(is_available=True).select_related('category').order_by('category', 'name')
    category_id = request.query_params.get('category_id', '').strip()
    if category_id.isdigit():
        products = products.filter(category_id=int(category_id))
    out = []
    for p in products:
        price = float(p.get_price_with_discount())
        item = {
            'id': p.id,
            'name': p.name,
            'slug': p.slug,
            'price': float(p.price),
            'price_with_discount': price if p.discount else None,
            'unit': p.unit,
            'stock': p.stock,
            'category_id': p.category_id,
            'category_name': p.category.name,
            'image_url': _product_image_url(request, p),
        }
        if p.calories_per_100g is not None:
            item['calories_per_100g'] = float(p.calories_per_100g)
        if p.protein_per_100g is not None:
            item['protein_per_100g'] = float(p.protein_per_100g)
        if p.fat_per_100g is not None:
            item['fat_per_100g'] = float(p.fat_per_100g)
        if p.carbs_per_100g is not None:
            item['carbs_per_100g'] = float(p.carbs_per_100g)
        if p.composition:
            item['composition'] = p.composition
        if p.shelf_life:
            item['shelf_life'] = p.shelf_life
        out.append(item)
    return Response(out)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_categories(request):
    """Список категорий с URL изображений."""
    categories = Category.objects.all().order_by('order', 'name')
    out = [{
        'id': c.id,
        'name': c.name,
        'slug': c.slug,
        'image_url': _category_image_url(request, c),
    } for c in categories]
    return Response(out)


# --- Cart (только для авторизованных) ---

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_cart(request):
    """Корзина пользователя."""
    items = UserCartItem.objects.filter(user=request.user).select_related('product')
    out = []
    for item in items:
        if not item.product.is_available or item.product.stock <= 0:
            continue
        price = float(item.product.get_price_with_discount())
        out.append({
            'product_id': item.product_id,
            'quantity': int(item.quantity),
            'price': price,
            'name': item.product.name,
            'image_url': _product_image_url(request, item.product),
        })
    return Response(out)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_cart_add(request):
    """Добавить в корзину. Body: { "product_id", "quantity" (опц., по умол. 1) }."""
    product_id = request.data.get('product_id')
    quantity = request.data.get('quantity', 1)
    try:
        product = Product.objects.get(id=product_id, is_available=True, stock__gt=0)
        qty = min(max(int(quantity), 1), product.stock)
    except (Product.DoesNotExist, ValueError, TypeError):
        return Response({'error': 'Товар не найден'}, status=status.HTTP_404_NOT_FOUND)
    item, created = UserCartItem.objects.get_or_create(
        user=request.user, product=product,
        defaults={'quantity': qty}
    )
    if not created:
        item.quantity = min(int(item.quantity) + qty, product.stock)
        item.save(update_fields=['quantity'])
    return Response({'success': True})


@api_view(['PUT', 'POST'])
@permission_classes([IsAuthenticated])
def api_cart_sync(request):
    """Полная синхронизация корзины. Body: { "items": [ {"product_id": 1, "quantity": 2}, ... ] }."""
    data = request.data
    items = data.get('items')
    if not isinstance(items, list):
        return Response({'error': 'items должен быть массивом'}, status=status.HTTP_400_BAD_REQUEST)
    UserCartItem.objects.filter(user=request.user).delete()
    for row in items:
        try:
            product_id = row.get('product_id')
            quantity = int(row.get('quantity', 1))
            if product_id is None or quantity < 1:
                continue
            product = Product.objects.get(id=product_id, is_available=True, stock__gt=0)
            qty = min(quantity, product.stock)
            UserCartItem.objects.create(user=request.user, product=product, quantity=qty)
        except (Product.DoesNotExist, ValueError, TypeError):
            continue
    return Response({'success': True})


# --- Orders ---

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_order_create(request):
    """Создать заказ из текущей корзины. Body: first_name, phone, address; опц.: email, comment, promo_code, payment_method, delivery_method, delivery_date, delivery_time_slot."""
    data = request.data
    first_name = (data.get('first_name') or data.get('name') or '').strip()
    phone = (data.get('phone') or '').strip()
    address = (data.get('address') or '').strip()
    if not first_name or not phone or not address:
        return Response({'error': 'Заполните имя, телефон и адрес'}, status=status.HTTP_400_BAD_REQUEST)
    items = UserCartItem.objects.filter(user=request.user).select_related('product')
    if not items.exists():
        return Response({'error': 'Корзина пуста'}, status=status.HTTP_400_BAD_REQUEST)
    from decimal import Decimal
    from django.conf import settings
    total = Decimal('0')
    order_items_data = []
    for item in items:
        if not item.product.is_available or item.product.stock <= 0:
            continue
        price = Decimal(str(item.product.get_price_with_discount()))
        qty = item.quantity
        item_total = price * qty
        total += item_total
        order_items_data.append((item.product, qty, price, item_total))
    if not order_items_data:
        return Response({'error': 'Нет доступных товаров в корзине'}, status=status.HTTP_400_BAD_REQUEST)
    free_min = Decimal(str(getattr(settings, 'FREE_DELIVERY_MIN', 500)))
    delivery_cost = Decimal('0') if total >= free_min else Decimal(str(getattr(settings, 'DELIVERY_COST', 250)))
    order_total = total + delivery_cost
    promo_code = (data.get('promo_code') or '').strip().upper()
    if promo_code in ('SALE', 'SALE10', 'SALE10%'):
        discount = int(getattr(settings, 'PROMO_DISCOUNT', 10))
        order_total = order_total * (Decimal(100) - Decimal(discount)) / 100
    user = request.user
    order_email = (data.get('email') or '').strip() or (user.email or '')
    order_comment = (data.get('comment') or '').strip()
    payment_method = (data.get('payment_method') or 'cash').strip().lower()
    if payment_method not in {'cash', 'card', 'sbp'}:
        payment_method = 'cash'
    delivery_method = (data.get('delivery_method') or 'delivery').strip().lower()
    if delivery_method not in {'delivery', 'pickup'}:
        delivery_method = 'delivery'
    delivery_date_raw = (data.get('delivery_date') or '').strip()
    delivery_date = None
    if delivery_date_raw:
        try:
            from datetime import date
            delivery_date = date.fromisoformat(delivery_date_raw)
        except ValueError:
            delivery_date = None
    delivery_time_slot = (data.get('delivery_time_slot') or '').strip()
    order = Order.objects.create(
        customer=user,
        first_name=first_name,
        last_name='',
        email=order_email,
        phone=phone,
        address=address,
        comment=order_comment,
        payment_method=payment_method,
        delivery_method=delivery_method,
        delivery_date=delivery_date,
        delivery_time_slot=delivery_time_slot,
        subtotal=total,
        delivery_cost=delivery_cost,
        total=order_total,
        status='new',
        payment_reference=(f'SBP-{user.id}-{timezone.now().strftime("%H%M%S")}') if payment_method == 'sbp' else '',
        sbp_expires_at=(timezone.now() + timedelta(minutes=20)) if payment_method == 'sbp' else None,
    )
    for product, qty, price, item_total in order_items_data:
        OrderItem.objects.create(order=order, product=product, quantity=qty, price=price, total=item_total)
    UserCartItem.objects.filter(user=request.user).delete()
    return Response({
        'order_id': order.id,
        'total': float(order_total),
        'status': order.status,
        'status_display': order.get_status_display(),
        'payment_method': order.payment_method,
        'payment_method_display': order.get_payment_method_display(),
        'delivery_method': order.delivery_method,
        'delivery_method_display': order.get_delivery_method_display(),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_orders(request):
    """История заказов пользователя."""
    orders = Order.objects.filter(customer=request.user).prefetch_related('items').order_by('-created_at')
    out = []
    for order in orders:
        items = [{
            'product_id': oi.product_id,
            'name': oi.product.name,
            'quantity': int(oi.quantity),
            'price': float(oi.price),
            'total': float(oi.total),
        } for oi in order.items.select_related('product')]
        out.append({
            'id': order.id,
            'created_at': order.created_at.isoformat(),
            'total': float(order.total),
            'delivery_cost': float(order.delivery_cost),
            'subtotal': float(order.subtotal),
            'address': order.address,
            'phone': order.phone,
            'status': order.status,
            'status_display': order.get_status_display(),
            'payment_method': order.payment_method,
            'payment_method_display': order.get_payment_method_display(),
            'delivery_method': order.delivery_method,
            'delivery_method_display': order.get_delivery_method_display(),
            'delivery_date': order.delivery_date.isoformat() if order.delivery_date else None,
            'delivery_time_slot': order.delivery_time_slot,
            'items': items,
        })
    return Response(out)
