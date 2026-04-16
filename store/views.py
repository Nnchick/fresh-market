"""
Views приложения store — «Свежий Рынок».
"""

from decimal import Decimal
from datetime import timedelta
import base64
import io
import json
import re
import socket
import uuid
from difflib import SequenceMatcher
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.generic import ListView, DetailView, FormView, TemplateView
from django.views.generic.edit import CreateView
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse, reverse_lazy
from django.db.models import Q, Count, Sum, Case, When, IntegerField
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django import forms as django_forms
import qrcode
try:
    from yookassa import Configuration, Payment
except Exception:
    Configuration = None
    Payment = None

from .models import Product, Category, Order, OrderItem, Subscriber, ProductReview, CallbackRequest, News, Banner, Customer
from .forms import CustomerRegistrationForm, CheckoutForm, AddToCartForm, ProductReviewForm, ProfileEditForm, EmailLoginForm
from .utils import send_order_notification


def _normalize_search_word(word):
    """Нормализация слова для мягкого сравнения (ошибки/окончания)."""
    w = (word or '').strip().lower().replace('ё', 'е')
    w = re.sub(r'[^a-zа-я0-9]+', '', w)
    if len(w) >= 6:
        for suffix in ('иями', 'ями', 'ами', 'иями', 'ого', 'ему', 'ому'):
            if w.endswith(suffix):
                w = w[:-len(suffix)]
                break
    if len(w) >= 5:
        for suffix in ('ов', 'ев', 'ей', 'ах', 'ях'):
            if w.endswith(suffix):
                w = w[:-len(suffix)]
                break
    if len(w) >= 4 and w[-1:] in ('ы', 'и', 'а', 'я', 'у', 'ю', 'е', 'о'):
        w = w[:-1]
    return w


def _tokenize_search_text(text):
    return re.findall(r'[A-Za-zА-Яа-я0-9]+', (text or '').lower().replace('ё', 'е'))


def _is_fuzzy_match(query, text):
    """
    Мягкое совпадение: учитывает окончания слов и небольшие опечатки.
    Пример: "банан" ~ "бананы", "банн" ~ "банан".
    """
    q_tokens = _tokenize_search_text(query)
    if not q_tokens:
        return False
    t_tokens = _tokenize_search_text(text)
    if not t_tokens:
        return False
    t_norm = [_normalize_search_word(t) for t in t_tokens]

    for q in q_tokens:
        qn = _normalize_search_word(q)
        ok = False
        for i, t in enumerate(t_tokens):
            tn = t_norm[i]
            if q in t or qn == tn or (qn and qn in tn) or (tn and tn in qn):
                ok = True
                break
            if qn and tn and SequenceMatcher(None, qn, tn).ratio() >= 0.74:
                ok = True
                break
        if not ok:
            return False
    return True


def _create_card_payment(order, request):
    """Создать платеж в YooKassa и вернуть URL подтверждения."""
    from django.conf import settings
    shop_id = str(getattr(settings, 'YOOKASSA_SHOP_ID', '') or '').strip()
    secret_key = str(getattr(settings, 'YOOKASSA_SECRET_KEY', '') or '').strip()
    if not shop_id or not secret_key:
        return None, 'Онлайн-оплата временно недоступна: не настроены ключи платежного шлюза.'
    if Payment is None or Configuration is None:
        return None, 'Онлайн-оплата временно недоступна: модуль YooKassa не установлен.'

    Configuration.account_id = shop_id
    Configuration.secret_key = secret_key

    return_url = (
        getattr(settings, 'YOOKASSA_RETURN_URL', '').strip()
        or request.build_absolute_uri(reverse('store:card_payment_return', args=[order.id]))
    )
    idempotence_key = str(uuid.uuid4())
    payment = Payment.create({
        'amount': {
            'value': f'{order.total:.2f}',
            'currency': 'RUB',
        },
        'capture': True,
        'description': f'Оплата заказа #{order.id} Fresh Market',
        'confirmation': {
            'type': 'redirect',
            'return_url': return_url,
        },
        'metadata': {
            'order_id': str(order.id),
        },
    }, idempotence_key)

    confirmation_url = None
    if getattr(payment, 'confirmation', None):
        if isinstance(payment.confirmation, dict):
            confirmation_url = payment.confirmation.get('confirmation_url')
        else:
            confirmation_url = getattr(payment.confirmation, 'confirmation_url', None)
    if not confirmation_url:
        return None, 'Не удалось получить ссылку на оплату.'

    order.payment_reference = getattr(payment, 'id', '') or ''
    order.save(update_fields=['payment_reference'])
    return confirmation_url, None


def _sync_order_card_payment(order):
    """Синхронизировать статус заказа с YooKassa."""
    from django.conf import settings
    shop_id = str(getattr(settings, 'YOOKASSA_SHOP_ID', '') or '').strip()
    secret_key = str(getattr(settings, 'YOOKASSA_SECRET_KEY', '') or '').strip()
    if not order.payment_reference or not shop_id or not secret_key:
        return None
    if Payment is None or Configuration is None:
        return None

    Configuration.account_id = shop_id
    Configuration.secret_key = secret_key
    payment = Payment.find_one(order.payment_reference)
    payment_status = getattr(payment, 'status', None)
    if payment_status == 'succeeded' and order.status != 'paid':
        order.status = 'paid'
        order.paid_at = timezone.now()
        order.save(update_fields=['status', 'paid_at'])
    return payment_status


def _mark_order_paid(order):
    """Единая точка перевода заказа в статус «Оплачен»."""
    if order.status != 'paid':
        order.status = 'paid'
        order.paid_at = timezone.now()
        order.save(update_fields=['status', 'paid_at'])


def _resolve_public_base_url(request):
    """
    Базовый URL, доступный телефону в одной сети.
    Можно явно задать через settings.SBP_PUBLIC_BASE_URL,
    иначе при localhost/127.0.0.1 пытаемся подставить LAN-IP.
    """
    from django.conf import settings

    forced = str(getattr(settings, 'SBP_PUBLIC_BASE_URL', '') or '').strip()
    if forced:
        return forced.rstrip('/')

    scheme = 'https' if request.is_secure() else 'http'
    host = request.get_host()
    host_only = host.split(':')[0].lower()
    port = request.get_port()

    if host_only in ('127.0.0.1', 'localhost'):
        lan_ip = None
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(('8.8.8.8', 80))
                lan_ip = s.getsockname()[0]
        except Exception:
            lan_ip = None
        if lan_ip:
            return f'{scheme}://{lan_ip}:{port}'

    return f'{scheme}://{host}'


def _get_recommended_products(request, limit=8):
    """
    Простейшая персонализация:
    1) категории из прошлых заказов пользователя,
    2) если данных нет — популярные товары.
    """
    base_qs = Product.objects.filter(is_available=True, stock__gt=0).select_related('category')
    if request.user.is_authenticated:
        cat_ids = list(
            OrderItem.objects.filter(order__customer=request.user)
            .values_list('product__category_id', flat=True)
        )
        if cat_ids:
            return base_qs.filter(category_id__in=cat_ids).distinct()[:limit]
    recent_ids = request.session.get('recently_viewed', []) if hasattr(request, 'session') else []
    if recent_ids:
        cats = list(Product.objects.filter(id__in=recent_ids).values_list('category_id', flat=True))
        if cats:
            return base_qs.filter(category_id__in=cats).distinct()[:limit]
    return base_qs.order_by('-discount', '-stock')[:limit]


def search_autocomplete(request):
    """API для автодополнения поиска."""
    q = request.GET.get('q', '').strip()[:50]
    if len(q) < 2:
        return JsonResponse({'results': []})
    base_qs = Product.objects.filter(is_available=True, stock__gt=0).select_related('category')
    direct_qs = base_qs.filter(
        Q(name__icontains=q) |
        Q(description__icontains=q) |
        Q(category__name__icontains=q)
    ).order_by('-discount', 'name').distinct()

    products = list(direct_qs[:8])
    if len(products) < 8:
        known_ids = {p.id for p in products}
        fuzzy_candidates = base_qs.exclude(id__in=known_ids)[:400]
        for p in fuzzy_candidates:
            haystack = f'{p.name} {p.category.name if p.category else ""} {p.description or ""}'
            if _is_fuzzy_match(q, haystack):
                products.append(p)
                known_ids.add(p.id)
                if len(products) >= 8:
                    break

    results = [
        {
            'name': p.name,
            'url': reverse('store:product_detail', args=[p.slug]),
            'price': float(p.get_price_with_discount()),
            'category': p.category.name,
        }
        for p in products
    ]
    return JsonResponse({'results': results})


class IndexView(TemplateView):
    """Главная страница."""
    template_name = 'store/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()[:8]
        context['popular_categories'] = Category.objects.annotate(
            product_count=Count('products')
        ).filter(product_count__gt=0).order_by('-product_count')[:6]
        context['news_list'] = News.objects.filter(is_published=True)[:3]
        context['banners'] = Banner.objects.filter(is_active=True)[:5]
        context['popular_products'] = Product.objects.filter(
            is_available=True,
            stock__gt=0
        ).select_related('category')[:8]
        context['promo_products'] = Product.objects.filter(
            is_available=True, stock__gt=0, discount__gt=0
        ).select_related('category')[:4]
        context['recommended_products'] = _get_recommended_products(self.request, limit=8)
        return context


class CatalogView(ListView):
    """Каталог товаров с фильтрами."""
    model = Product
    template_name = 'store/catalog.html'
    context_object_name = 'products'
    paginate_by = 12

    def get_queryset(self):
        self._search_ranked_ids = None
        qs = Product.objects.filter(is_available=True).select_related('category')
        if self.request.GET.get('in_stock', '1') != '0':
            qs = qs.filter(stock__gt=0)

        category_slug = self.request.GET.get('category')
        if category_slug:
            qs = qs.filter(category__slug=category_slug)

        price_min = self.request.GET.get('price_min')
        if price_min:
            try:
                qs = qs.filter(price__gte=Decimal(price_min))
            except (ValueError, TypeError):
                pass

        price_max = self.request.GET.get('price_max')
        if price_max:
            try:
                qs = qs.filter(price__lte=Decimal(price_max))
            except (ValueError, TypeError):
                pass

        discount_filter = self.request.GET.get('discount')
        if discount_filter == '1':
            qs = qs.filter(discount__gt=0)

        unit_filter = self.request.GET.get('unit')
        if unit_filter:
            qs = qs.filter(unit=unit_filter)

        search = (self.request.GET.get('q') or '').strip()
        if search:
            # Точные совпадения по текстовым полям.
            direct_ids = list(
                qs.filter(
                    Q(name__icontains=search) |
                    Q(description__icontains=search) |
                    Q(category__name__icontains=search)
                ).values_list('id', flat=True)
            )

            # Мягкие совпадения только по НАЗВАНИЮ товара (для опечаток),
            # чтобы не раздувать выдачу совпадениями из длинных описаний.
            query_tokens = _tokenize_search_text(search)
            query_norm = [_normalize_search_word(t) for t in query_tokens if t]
            fuzzy_ids = []
            if query_norm:
                for p in qs[:800]:
                    name_tokens = _tokenize_search_text(p.name)
                    name_norm = [_normalize_search_word(t) for t in name_tokens if t]
                    if not name_norm:
                        continue

                    # Каждый токен запроса должен найти близкий токен в названии.
                    all_tokens_match = True
                    for qn in query_norm:
                        token_match = False
                        for tn in name_norm:
                            if (
                                qn == tn
                                or qn in tn
                                or tn in qn
                                or SequenceMatcher(None, qn, tn).ratio() >= 0.82
                            ):
                                token_match = True
                                break
                        if not token_match:
                            all_tokens_match = False
                            break

                    if all_tokens_match:
                        fuzzy_ids.append(p.id)

            matched_ids = list(set(direct_ids) | set(fuzzy_ids))
            qs = qs.filter(id__in=matched_ids)

            # Ранжирование: точное/префиксное совпадение имени выше,
            # далее мягкие совпадения и совпадения по описанию/категории.
            direct_set = set(direct_ids)
            qn_join = " ".join(query_norm)

            scored = []
            for p in qs:
                name = (p.name or "").lower()
                cat = (p.category.name if p.category else "").lower()
                desc = (p.description or "").lower()
                name_norm_tokens = [_normalize_search_word(t) for t in _tokenize_search_text(name) if t]
                name_norm_join = " ".join(name_norm_tokens)

                score = 0
                if p.id in direct_set:
                    score += 100
                if search.lower() == name:
                    score += 120
                elif name.startswith(search.lower()):
                    score += 90
                elif search.lower() in name:
                    score += 70
                if qn_join and (name_norm_join.startswith(qn_join) or qn_join in name_norm_join):
                    score += 60
                if search.lower() in cat:
                    score += 20
                if search.lower() in desc:
                    score += 10
                # Небольшой бонус товарам с наличием.
                if p.stock > 0:
                    score += 5

                scored.append((p.id, score))

            scored.sort(key=lambda x: x[1], reverse=True)
            self._search_ranked_ids = [pid for pid, _ in scored]

        order = self.request.GET.get('order', 'name')
        if self._search_ranked_ids:
            rank_order = Case(
                *[When(id=pid, then=pos) for pos, pid in enumerate(self._search_ranked_ids)],
                output_field=IntegerField(),
            )
            if order == 'price_asc':
                qs = qs.order_by(rank_order, 'price')
            elif order == 'price_desc':
                qs = qs.order_by(rank_order, '-price')
            elif order == 'popular':
                qs = qs.order_by(rank_order, '-discount', '-stock', 'name')
            else:
                qs = qs.order_by(rank_order, 'name')
        else:
            if order == 'price_asc':
                qs = qs.order_by('price')
            elif order == 'price_desc':
                qs = qs.order_by('-price')
            elif order == 'popular':
                qs = qs.order_by('-discount', '-stock', 'name')
            elif order == 'name':
                qs = qs.order_by('name')
            else:
                qs = qs.order_by('name')

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['current_category'] = self.request.GET.get('category')
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_order'] = self.request.GET.get('order', 'name')
        context['selected_unit'] = self.request.GET.get('unit', '')
        context['selected_price_min'] = self.request.GET.get('price_min', '')
        context['selected_price_max'] = self.request.GET.get('price_max', '')
        context['selected_in_stock'] = self.request.GET.get('in_stock', '1')
        context['selected_discount'] = self.request.GET.get('discount', '')
        context['products_total'] = context.get('paginator').count if context.get('paginator') else len(context.get('products', []))
        active_filters = []
        if context['search_query']:
            active_filters.append({'key': 'q', 'label': f"Поиск: {context['search_query']}"})
        if context['current_category']:
            cat = Category.objects.filter(slug=context['current_category']).first()
            active_filters.append({'key': 'category', 'label': f"Категория: {cat.name if cat else context['current_category']}"})
        if context['selected_price_min']:
            active_filters.append({'key': 'price_min', 'label': f"Цена от: {context['selected_price_min']} ₽"})
        if context['selected_price_max']:
            active_filters.append({'key': 'price_max', 'label': f"Цена до: {context['selected_price_max']} ₽"})
        if context['selected_discount'] == '1':
            active_filters.append({'key': 'discount', 'label': 'Со скидкой'})
        if context['selected_in_stock'] != '0':
            active_filters.append({'key': 'in_stock', 'label': 'Только в наличии'})
        if context['selected_unit']:
            unit_map = {'kg': 'кг', 'pcs': 'шт', 'l': 'л', 'g': 'г', 'ml': 'мл'}
            active_filters.append({'key': 'unit', 'label': f"Единица: {unit_map.get(context['selected_unit'], context['selected_unit'])}"})
        context['active_filters'] = active_filters
        context['recommended_products'] = _get_recommended_products(self.request, limit=6)
        return context


class ProductDetailView(DetailView):
    """Страница товара."""
    model = Product
    template_name = 'store/product_detail.html'
    context_object_name = 'product'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return Product.objects.filter(is_available=True).select_related('category')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['review_form'] = ProductReviewForm()
        context['reviews'] = ProductReview.objects.filter(product=self.object, is_moderated=True)[:10]
        context['related_products'] = Product.objects.filter(
            category=self.object.category,
            is_available=True,
            stock__gt=0
        ).exclude(id=self.object.id).select_related('category')[:4]
        return context

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        product = self.object
        if product:
            recent = request.session.get('recently_viewed', [])
            if not isinstance(recent, list):
                recent = []
            recent = [int(x) for x in recent if str(x).isdigit()]
            if product.id in recent:
                recent.remove(product.id)
            recent.insert(0, product.id)
            request.session['recently_viewed'] = recent[:10]
            request.session.modified = True
        return response

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = ProductReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.product = self.object
            review.save()
            messages.success(request, 'Спасибо за отзыв! Он появится после модерации.')
        else:
            messages.warning(request, 'Проверьте данные в форме.')
        return redirect('store:product_detail', slug=self.object.slug)


def cart_view(request):
    """Страница корзины."""
    return render(request, 'store/cart.html')


def add_to_cart(request):
    """Добавить товар в корзину."""
    if request.method != 'POST':
        return redirect('store:index')

    product_id = request.POST.get('product_id')
    quantity = request.POST.get('quantity', 1)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    try:
        product = Product.objects.get(id=product_id, is_available=True, stock__gt=0)
        qty = Decimal(str(quantity))
        if qty <= 0:
            raise ValueError('Invalid quantity')
        if product.unit in ('pcs', 'kg', 'l', 'g', 'ml'):
            qty = Decimal(int(qty))
            if qty < 1:
                qty = Decimal('1')
    except (Product.DoesNotExist, ValueError, TypeError):
        if is_ajax:
            return JsonResponse({'success': False, 'message': 'Невозможно добавить товар.'})
        messages.error(request, 'Невозможно добавить товар в корзину.')
        return redirect('store:catalog')

    from .cart_helpers import get_cart_dict, set_cart_dict
    cart = get_cart_dict(request)
    key = str(product.id)
    cart[key] = str(Decimal(str(cart.get(key, 0))) + qty)
    set_cart_dict(request, cart)

    cart_count = len(cart)
    if is_ajax:
        return JsonResponse({
            'success': True,
            'message': f'«{product.name}» добавлен в корзину.',
            'cart_count': cart_count
        })
    messages.success(request, f'«{product.name}» добавлен в корзину.')
    next_url = request.POST.get('next', request.META.get('HTTP_REFERER', reverse('store:catalog')))
    return redirect(next_url)


def update_cart_item(request):
    """Обновить количество товара в корзине (AJAX)."""
    if request.method != 'POST':
        return JsonResponse({'success': False})
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    if not is_ajax:
        return JsonResponse({'success': False})

    product_id = request.POST.get('product_id')
    quantity = request.POST.get('quantity')
    try:
        product = Product.objects.get(id=product_id, is_available=True, stock__gt=0)
        qty = Decimal(str(quantity))
        if qty <= 0:
            from .cart_helpers import get_cart_dict, set_cart_dict
            cart = get_cart_dict(request)
            cart.pop(str(product_id), None)
            set_cart_dict(request, cart)
            cart_count = len(cart)
            from .context_processors import cart_context
            ctx = cart_context(request)
            cart_total = sum(float(item['total']) for item in ctx['cart_items'])
            delivery = float(ctx.get('cart_delivery_cost', 0))
            return JsonResponse({
                'success': True,
                'cart_count': cart_count,
                'cart_total': cart_total,
                'cart_total_with_delivery': cart_total + delivery,
                'removed': True,
            })
        qty = min(qty, Decimal(str(product.stock)))
        if product.unit in ('pcs', 'kg', 'l', 'g', 'ml'):
            qty = Decimal(int(qty))
            if qty < 1:
                qty = Decimal('1')
        from .cart_helpers import get_cart_dict, set_cart_dict
        cart = get_cart_dict(request)
        cart[str(product_id)] = str(qty)
        set_cart_dict(request, cart)
    except (Product.DoesNotExist, ValueError, TypeError):
        return JsonResponse({'success': False})

    cart_count = len(cart)
    price = product.get_price_with_discount()
    item_total = float(price * qty)
    from .context_processors import cart_context
    ctx = cart_context(request)
    cart_total = sum(float(item['total']) for item in ctx['cart_items'])
    delivery = float(ctx.get('cart_delivery_cost', 0))
    return JsonResponse({
        'success': True,
        'item_total': item_total,
        'cart_count': cart_count,
        'cart_total': cart_total,
        'cart_total_with_delivery': cart_total + delivery,
    })


def remove_from_cart(request, product_id):
    """Удалить товар из корзины."""
    if request.method not in ('GET', 'POST'):
        return redirect('store:cart')
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    from .cart_helpers import get_cart_dict, set_cart_dict
    cart = get_cart_dict(request)
    cart.pop(str(product_id), None)
    set_cart_dict(request, cart)
    cart_count = len(cart)
    if is_ajax:
        from .context_processors import cart_context
        ctx = cart_context(request)
        cart_total = sum(float(item['total']) for item in ctx['cart_items'])
        delivery = float(ctx.get('cart_delivery_cost', 0))
        return JsonResponse({
            'success': True,
            'message': 'Товар удалён из корзины.',
            'cart_count': cart_count,
            'cart_total': cart_total,
            'cart_total_with_delivery': cart_total + delivery,
        })
    messages.success(request, 'Товар удалён из корзины.')
    return redirect('store:cart')


def mini_cart_fragment(request):
    """HTML-фрагмент мини-корзины для актуализации после AJAX-действий."""
    html = render_to_string('store/_mini_cart_items.html', request=request)
    from .context_processors import cart_context
    ctx = cart_context(request)
    return JsonResponse({
        'success': True,
        'html': html,
        'cart_count': ctx.get('cart_count', 0),
        'cart_total_with_delivery': ctx.get('cart_total_with_delivery', 0),
    })


def favorites_view(request):
    """Страница избранного."""
    return render(request, 'store/favorites.html')


def clear_favorites(request):
    """Очистить избранное."""
    request.session['favorites'] = []
    request.session.modified = True
    messages.success(request, 'Избранное очищено.')
    return redirect('store:favorites')


def add_to_favorites(request):
    """Добавить товар в избранное (AJAX)."""
    if request.method != 'POST':
        return JsonResponse({'success': False})
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'success': False})
    product_id = request.POST.get('product_id')
    try:
        product = Product.objects.get(id=product_id, is_available=True)
    except (Product.DoesNotExist, ValueError, TypeError):
        return JsonResponse({'success': False})
    fav = request.session.get('favorites', [])
    if not isinstance(fav, list):
        fav = []
    pid = product.id
    if pid not in fav:
        fav.append(pid)
        request.session['favorites'] = fav
        request.session.modified = True
    return JsonResponse({'success': True, 'favorite_count': len(fav)})


def callback_request(request):
    """Заказать звонок."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        if name and len(phone) >= 10:
            CallbackRequest.objects.create(name=name, phone=phone)
            messages.success(request, 'Заявка принята! Мы перезвоним в ближайшее время.')
        else:
            messages.warning(request, 'Укажите имя и телефон. Поддержка: FreshMarketKMV@yandex.ru, +7 909 750 85 71.')
    return redirect(request.META.get('HTTP_REFERER', reverse('store:index')))


def newsletter_subscribe(request):
    """Подписка на рассылку."""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if email and '@' in email:
            Subscriber.objects.get_or_create(email=email)
            messages.success(request, 'Спасибо за подписку!')
        else:
            messages.warning(request, 'Введите корректный email. Поддержка: FreshMarketKMV@yandex.ru, +7 909 750 85 71.')
    return redirect(request.META.get('HTTP_REFERER', reverse('store:index')))


def compare_view(request):
    """Страница сравнения товаров."""
    return render(request, 'store/compare.html')


def add_to_compare(request, product_id):
    """Добавить в сравнение (редирект)."""
    try:
        Product.objects.get(id=product_id, is_available=True)
    except Product.DoesNotExist:
        messages.warning(request, 'Товар не найден.')
        return redirect('store:catalog')
    compare = request.session.get('compare', [])
    if not isinstance(compare, list):
        compare = []
    pid = int(product_id)
    if pid not in compare:
        compare.append(pid)
        if len(compare) > 4:
            compare = compare[-4:]
        request.session['compare'] = compare
        request.session.modified = True
    messages.success(request, 'Товар добавлен в сравнение.')
    return redirect(request.META.get('HTTP_REFERER', reverse('store:catalog')))


def remove_from_compare(request, product_id):
    """Удалить из сравнения."""
    compare = request.session.get('compare', [])
    compare = [x for x in compare if int(x) != int(product_id)]
    request.session['compare'] = compare
    request.session.modified = True
    return redirect('store:compare')


def product_quick_view(request, product_id):
    """API для быстрого просмотра товара (JSON)."""
    try:
        product = Product.objects.get(id=product_id, is_available=True)
    except Product.DoesNotExist:
        return JsonResponse({'success': False})
    return JsonResponse({
        'success': True,
        'name': product.name,
        'slug': product.slug,
        'url': reverse('store:product_detail', args=[product.slug]),
        'price': float(product.price),
        'price_discount': float(product.get_price_with_discount()),
        'discount': product.discount,
        'unit': product.get_unit_display_full(),
        'stock': product.stock,
        'category': product.category.name,
        'image': product.image.url if product.image else '',
    })


def remove_from_favorites(request, product_id):
    """Удалить товар из избранного (AJAX)."""
    if request.method not in ('GET', 'POST'):
        return JsonResponse({'success': False})
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'success': False})
    fav = request.session.get('favorites', [])
    fav = [x for x in fav if int(x) != int(product_id)]
    request.session['favorites'] = fav
    request.session.modified = True
    return JsonResponse({'success': True, 'favorite_count': len(fav)})


def server_error(request):
    """Кастомная страница 500."""
    return render(request, '500.html', status=500)


def bad_request(request, exception):
    """Кастомная страница 400."""
    return render(request, '400.html', status=400)


def permission_denied(request, exception):
    """Кастомная страница 403."""
    return render(request, '403.html', status=403)


def page_not_found(request, exception):
    """Кастомная страница 404."""
    return render(request, '404.html', status=404)


def repeat_order_view(request, order_id):
    """Повторить заказ — добавить товары в корзину."""
    if not request.user.is_authenticated:
        messages.warning(request, 'Войдите, чтобы повторить заказ.')
        return redirect('store:login')
    order = get_object_or_404(Order, id=order_id)
    if order.customer != request.user:
        messages.warning(request, 'Заказ не найден.')
        return redirect('store:account')
    from .cart_helpers import get_cart_dict, set_cart_dict
    cart = get_cart_dict(request)
    for item in order.items.select_related('product').all():
        if item.product.is_available and item.product.stock > 0:
            key = str(item.product.id)
            old = Decimal(str(cart.get(key, 0)))
            new_qty = min(old + item.quantity, Decimal(str(item.product.stock)))
            cart[key] = str(new_qty)
    set_cart_dict(request, cart)
    messages.success(request, 'Товары из заказа добавлены в корзину.')
    return redirect('store:cart')


def set_city_view(request):
    """Выбор города (сохранить в сессию)."""
    if request.method == 'POST':
        city = request.POST.get('city', 'essentuki')
        valid_slugs = ['essentuki', 'pyatigorsk', 'kislovodsk', 'zheleznovodsk', 'mineralnye_vody', 'lermontov', 'georgievsk', 'stavropol']
        if city in valid_slugs:
            request.session['city'] = city
            request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER', reverse('store:index')))


def about_view(request):
    """Страница О нас / Контакты."""
    return render(request, 'store/about.html')


def support_view(request):
    """Страница поддержки."""
    return render(request, 'store/support.html')


def delivery_payment_view(request):
    """Публичная страница Доставка и оплата."""
    return render(request, 'store/delivery_payment.html')


def returns_policy_view(request):
    """Публичная страница Возврат и обмен."""
    return render(request, 'store/returns_policy.html')


def privacy_policy_view(request):
    """Публичная страница Политика конфиденциальности."""
    return render(request, 'store/privacy_policy.html')


def terms_view(request):
    """Публичная страница Пользовательское соглашение."""
    return render(request, 'store/terms.html')


def admin_dashboard_view(request):
    """Простая аналитика для staff/admin."""
    if not request.user.is_authenticated or not request.user.is_staff:
        messages.warning(request, 'Доступ только для администратора.')
        return redirect('store:login')
    orders = Order.objects.all()
    total_revenue = orders.exclude(status='cancelled').aggregate(v=Sum('total')).get('v') or 0
    month_start = timezone.localdate().replace(day=1)
    month_orders = orders.filter(created_at__date__gte=month_start).exclude(status='cancelled')
    month_revenue = month_orders.aggregate(v=Sum('total')).get('v') or 0
    paid_orders = orders.filter(status='paid')
    average_check = (total_revenue / orders.exclude(status='cancelled').count()) if orders.exclude(status='cancelled').count() else 0
    paid_share = (paid_orders.count() * 100 / orders.count()) if orders.count() else 0
    top_products = (
        OrderItem.objects.values('product__name')
        .annotate(q=Sum('quantity'), revenue=Sum('total'))
        .order_by('-q')[:10]
    )
    top_categories = (
        OrderItem.objects.values('product__category__name')
        .annotate(q=Sum('quantity'), revenue=Sum('total'))
        .order_by('-q')[:8]
    )
    status_stats = (
        orders.values('status')
        .annotate(c=Count('id'))
        .order_by('status')
    )
    return render(request, 'store/admin_dashboard.html', {
        'total_revenue': total_revenue,
        'month_revenue': month_revenue,
        'orders_count': orders.count(),
        'month_orders_count': month_orders.count(),
        'users_count': Customer.objects.count(),
        'average_check': average_check,
        'paid_share': paid_share,
        'top_products': top_products,
        'top_categories': top_categories,
        'status_stats': status_stats,
    })


class NewsListView(ListView):
    """Список новостей."""
    model = News
    template_name = 'store/news_list.html'
    context_object_name = 'news_list'
    paginate_by = 8

    def get_queryset(self):
        return News.objects.filter(is_published=True).order_by('-created_at')


class NewsDetailView(DetailView):
    """Детальная страница новости."""
    model = News
    template_name = 'store/news_detail.html'
    context_object_name = 'news'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return News.objects.filter(is_published=True)


def checkout_view(request):
    """Оформление заказа."""
    from .cart_helpers import get_cart_dict, set_cart_dict
    if not request.user.is_authenticated:
        messages.warning(
            request,
            'Для оформления заказа войдите в аккаунт. Если не получается, поддержка: FreshMarketKMV@yandex.ru, +7 909 750 85 71.'
        )
        return redirect(f"{reverse('store:login')}?next={reverse('store:checkout')}")
    cart = get_cart_dict(request)
    if not cart:
        messages.warning(request, 'Корзина пуста.')
        return redirect('store:catalog')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if request.user.is_authenticated:
            # Авторизованный пользователь уже известен — в форме оставляем только адрес и детали доставки.
            for field_name in ('first_name', 'last_name', 'email', 'phone'):
                form.fields[field_name].required = False
                form.fields[field_name].widget = django_forms.HiddenInput()
        if form.is_valid():
            order = form.save(commit=False)
            order.customer = request.user if request.user.is_authenticated else None
            order.session_key = request.session.session_key or ''

            total = Decimal('0')
            items_data = []

            for product_id_str, qty in cart.items():
                try:
                    product = Product.objects.get(id=int(product_id_str))
                    qty_dec = Decimal(str(qty))
                    price = product.get_price_with_discount()
                    item_total = price * qty_dec
                    total += item_total
                    items_data.append((product, qty_dec, price, item_total))
                except (Product.DoesNotExist, ValueError):
                    continue

            from django.conf import settings
            promo = (request.POST.get('promo_code') or '').strip().upper()
            promo_discount = int(getattr(settings, 'PROMO_DISCOUNT', 10))
            if promo and promo in ('SALE', 'SALE10', 'SALE10%'):
                total = total * (Decimal(100) - Decimal(promo_discount)) / 100
                messages.success(request, f'Промокод применён! Скидка {promo_discount}%.')

            city = request.session.get('city', 'essentuki')
            city_delivery = getattr(settings, 'CITY_DELIVERY', {})
            if city in city_delivery:
                dcost, dfree = city_delivery[city]
                delivery_cost = Decimal('0') if total >= Decimal(str(dfree)) else Decimal(str(dcost))
            else:
                delivery_cost = Decimal('0') if total >= Decimal(str(getattr(settings, 'FREE_DELIVERY_MIN', 500))) else Decimal(str(getattr(settings, 'DELIVERY_COST', 250)))
            order.subtotal = total
            order.delivery_cost = delivery_cost
            order.total = total + delivery_cost
            order.first_name = (request.user.first_name or '').strip() or (request.user.email or '').split('@')[0]
            order.last_name = (request.user.last_name or '').strip()
            order.email = (request.user.email or '').strip() or (form.cleaned_data.get('email') or '').strip()
            order.phone = (request.user.phone or '').strip() or (form.cleaned_data.get('phone') or '').strip()
            order.delivery_method = 'delivery'
            order.delivery_date = timezone.localdate()
            selected_slot = form.cleaned_data.get('delivery_time_slot') or 'asap'
            custom_time = (form.cleaned_data.get('custom_delivery_time') or '').strip()
            if selected_slot == 'asap':
                order.delivery_time_slot = 'В течение 1-2 часов'
            elif selected_slot == 'custom' and custom_time:
                order.delivery_time_slot = f'К {custom_time}'
            else:
                order.delivery_time_slot = f'К {selected_slot}'
            if order.payment_method == 'sbp':
                order.payment_reference = f'SBP-{uuid.uuid4().hex[:12].upper()}'
                order.sbp_expires_at = timezone.now() + timedelta(minutes=20)
            order.save()

            for product, qty, price, item_total in items_data:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    price=price,
                    total=item_total
                )

            send_order_notification(order)

            if order.payment_method == 'sbp':
                set_cart_dict(request, {})
                messages.info(request, f'Заказ #{order.id} создан. Завершите оплату через СБП.')
                return redirect('store:sbp_payment', order_id=order.id)
            if order.payment_method == 'card':
                # Демо-режим: локальная страница ввода карты без внешнего шлюза.
                order.payment_reference = order.payment_reference or f'CARD-{uuid.uuid4().hex[:12].upper()}'
                order.save(update_fields=['payment_reference'])
                set_cart_dict(request, {})
                messages.info(request, f'Заказ #{order.id} создан. Введите данные карты для завершения оплаты.')
                return redirect('store:card_payment', order_id=order.id)
            set_cart_dict(request, {})
            messages.success(request, f'Заказ #{order.id} оформлен. Мы свяжемся с вами в ближайшее время.')
            return redirect('store:order_success', order_id=order.id)
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
                'phone': request.user.phone or '',
                'address': request.user.address or '',
                'delivery_time_slot': 'asap',
            }
        form = CheckoutForm(initial=initial)
        if request.user.is_authenticated:
            for field_name in ('first_name', 'last_name', 'email', 'phone'):
                form.fields[field_name].required = False
                form.fields[field_name].widget = django_forms.HiddenInput()

    return render(request, 'store/checkout.html', {'form': form})


def order_success_view(request, order_id):
    """Страница успешного заказа."""
    order = get_object_or_404(Order, id=order_id)
    if request.user.is_authenticated and order.customer != request.user:
        if not order.session_key or order.session_key != request.session.session_key:
            messages.warning(request, 'Заказ не найден.')
            return redirect('store:index')
    return render(request, 'store/order_success.html', {'order': order})


def sbp_payment_view(request, order_id):
    """Страница оплаты по СБП с QR-кодом (тестовый режим)."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        id=order_id,
    )
    if order.customer != request.user:
        messages.warning(request, 'Доступ к оплате этого заказа запрещен.')
        return redirect('store:account')
    if order.payment_method != 'sbp':
        messages.warning(request, 'Для этого заказа СБП не выбран.')
        return redirect('store:account')
    amount = f'{order.total:.2f}'
    if not order.payment_reference:
        order.payment_reference = f'SBP-{uuid.uuid4().hex[:12].upper()}'
        order.save(update_fields=['payment_reference'])
    base_url = _resolve_public_base_url(request)
    mobile_pay_url = f"{base_url}{reverse('store:sbp_mobile_pay', args=[order.id, order.payment_reference])}"
    # Для демо: QR содержит URL, чтобы камера телефона сразу открывала страницу оплаты.
    payload = mobile_pay_url
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    qr_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    expires_ts = int(order.sbp_expires_at.timestamp()) if order.sbp_expires_at else None
    return render(request, 'store/sbp_payment.html', {
        'order': order,
        'qr_b64': qr_b64,
        'sbp_link': mobile_pay_url,
        'expires_ts': expires_ts,
    })


def sbp_payment_status_view(request, order_id):
    """AJAX-статус оплаты СБП для автообновления страницы."""
    order = get_object_or_404(Order, id=order_id)
    if order.customer != request.user:
        return JsonResponse({'ok': False, 'error': 'forbidden'}, status=403)
    return JsonResponse({
        'ok': True,
        'status': order.status,
        'is_paid': order.status == 'paid',
    })


def sbp_mobile_pay_view(request, order_id, token):
    """
    Мобильная страница оплаты по QR.
    Открывается из банковского/камерного приложения после сканирования QR.
    """
    order = get_object_or_404(Order, id=order_id)
    if order.payment_method != 'sbp' or not order.payment_reference or token != order.payment_reference:
        return render(request, 'store/sbp_mobile_pay.html', {'order': order, 'invalid': True}, status=403)

    expired = bool(order.sbp_expires_at and timezone.now() > order.sbp_expires_at)
    if expired and order.status != 'paid':
        return render(request, 'store/sbp_mobile_pay.html', {
            'order': order,
            'expired': True,
            'invalid': False,
        })
    # Демо: открытие ссылки из QR (сканирование) сразу подтверждает оплату.
    if order.status != 'paid':
        _mark_order_paid(order)

    return render(request, 'store/sbp_mobile_pay.html', {
        'order': order,
        'expired': False,
        'invalid': False,
    })


def card_payment_view(request, order_id):
    """Демо-страница ввода карты и подтверждения оплаты."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        id=order_id,
    )
    if order.customer != request.user:
        messages.warning(request, 'Доступ к оплате этого заказа запрещен.')
        return redirect('store:account')
    if order.payment_method != 'card':
        messages.warning(request, 'Для этого заказа оплата картой не выбрана.')
        return redirect('store:account')

    if request.method == 'POST':
        card_number = re.sub(r'\s+', '', (request.POST.get('card_number') or ''))
        card_holder = (request.POST.get('card_holder') or '').strip()
        exp_date = (request.POST.get('exp_date') or '').strip()
        cvc = (request.POST.get('cvc') or '').strip()

        if not (card_number.isdigit() and 13 <= len(card_number) <= 19):
            messages.error(request, 'Проверьте номер карты.')
            return redirect('store:card_payment', order_id=order.id)
        if not card_holder:
            messages.error(request, 'Укажите имя держателя карты.')
            return redirect('store:card_payment', order_id=order.id)
        m = re.match(r'^(0[1-9]|1[0-2])\/(\d{2})$', exp_date)
        if not m:
            messages.error(request, 'Проверьте срок действия карты (формат MM/YY).')
            return redirect('store:card_payment', order_id=order.id)
        if not (cvc.isdigit() and len(cvc) in (3, 4)):
            messages.error(request, 'Проверьте CVC/CVV.')
            return redirect('store:card_payment', order_id=order.id)

        _mark_order_paid(order)
        messages.success(request, f'Оплата заказа #{order.id} успешно подтверждена.')
        return redirect('store:card_payment', order_id=order.id)

    return render(request, 'store/card_payment.html', {'order': order})


def payment_receipt_view(request, order_id):
    """Демо-чек по оплаченному заказу."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        id=order_id,
    )
    if order.customer != request.user:
        messages.warning(request, 'Доступ запрещён.')
        return redirect('store:account')
    if order.status != 'paid':
        messages.warning(request, 'Чек доступен только после оплаты.')
        if order.payment_method == 'sbp':
            return redirect('store:sbp_payment', order_id=order.id)
        if order.payment_method == 'card':
            return redirect('store:card_payment', order_id=order.id)
        return redirect('store:account')
    return render(request, 'store/payment_receipt.html', {'order': order})


def card_payment_return_view(request, order_id):
    """Возврат с платежной страницы банка после оплаты картой."""
    order = get_object_or_404(Order, id=order_id)
    if order.customer != request.user:
        messages.warning(request, 'Доступ к оплате этого заказа запрещен.')
        return redirect('store:account')
    payment_status = _sync_order_card_payment(order)
    if payment_status == 'succeeded':
        from .cart_helpers import set_cart_dict
        set_cart_dict(request, {})
        messages.success(request, f'Оплата заказа #{order.id} успешно подтверждена.')
        return redirect('store:order_success', order_id=order.id)
    if payment_status in ('canceled', 'pending'):
        messages.warning(request, f'Оплата заказа #{order.id} не завершена. Статус: {payment_status}.')
        return redirect('store:account')
    messages.warning(request, 'Не удалось проверить статус оплаты. Повторите позже или обратитесь в поддержку.')
    return redirect('store:account')


@csrf_exempt
@require_POST
def yookassa_webhook_view(request):
    """
    Webhook от YooKassa.
    Обновляет статус заказа по событию оплаты, даже если пользователь не вернулся на сайт.
    """
    from django.conf import settings
    if Payment is None or Configuration is None:
        return HttpResponse(status=503)

    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return HttpResponse(status=400)

    event = payload.get('event')
    obj = payload.get('object') or {}
    payment_id = obj.get('id')
    if not payment_id:
        return HttpResponse(status=400)

    shop_id = str(getattr(settings, 'YOOKASSA_SHOP_ID', '') or '').strip()
    secret_key = str(getattr(settings, 'YOOKASSA_SECRET_KEY', '') or '').strip()
    if not shop_id or not secret_key:
        return HttpResponse(status=503)

    try:
        Configuration.account_id = shop_id
        Configuration.secret_key = secret_key
        payment = Payment.find_one(payment_id)
    except Exception:
        return HttpResponse(status=502)

    payment_status = getattr(payment, 'status', '')
    metadata = getattr(payment, 'metadata', {}) or {}
    order_id = metadata.get('order_id')

    order = None
    if order_id and str(order_id).isdigit():
        order = Order.objects.filter(id=int(order_id)).first()
    if order is None:
        order = Order.objects.filter(payment_reference=payment_id).first()
    if order is None:
        return HttpResponse(status=200)

    if payment_status == 'succeeded' and event == 'payment.succeeded':
        if order.status != 'paid':
            order.status = 'paid'
            order.paid_at = timezone.now()
            order.save(update_fields=['status', 'paid_at'])
    elif payment_status in ('canceled', 'cancelled') or event == 'payment.canceled':
        if order.status in ('new', 'processing'):
            order.status = 'cancelled'
            order.save(update_fields=['status'])

    return HttpResponse(status=200)


@require_POST
def sbp_payment_confirm_view(request, order_id):
    """Тестовое подтверждение оплаты СБП."""
    order = get_object_or_404(Order, id=order_id)
    if order.customer != request.user:
        messages.warning(request, 'Доступ запрещён.')
        return redirect('store:account')
    if order.sbp_expires_at and timezone.now() > order.sbp_expires_at:
        messages.error(
            request,
            'Время оплаты истекло. Создайте новый заказ или свяжитесь с поддержкой: FreshMarketKMV@yandex.ru, +7 909 750 85 71.'
        )
        return redirect('store:account')
    _mark_order_paid(order)
    messages.success(request, f'Оплата заказа #{order.id} успешно подтверждена.')
    return redirect('store:order_success', order_id=order.id)


def _merge_cart_on_login(request):
    """Вызвать после входа пользователя — объединить корзину сессии с корзиной пользователя."""
    from .cart_helpers import merge_session_cart_into_user
    merge_session_cart_into_user(request)


# Сколько неудачных попыток входа подряд нужно, чтобы показать «Забыли пароль?» (2–3).
LOGIN_FAILURES_BEFORE_FORGOT_PASSWORD = 3


def login_view(request):
    """Вход по email и паролю — как в приложении, один аккаунт для сайта и приложения."""
    if request.user.is_authenticated:
        return redirect('store:account')
    session_key_failures = 'login_failed_attempts'
    if request.method == 'POST':
        form = EmailLoginForm(request.POST, request=request)
        if form.is_valid():
            user = form.cleaned_data['user']
            login(request, user)
            _merge_cart_on_login(request)
            request.session[session_key_failures] = 0
            messages.success(request, 'Вы вошли в аккаунт.')
            next_url = request.GET.get('next') or request.POST.get('next') or reverse('store:account')
            return redirect(next_url)
        email = (request.POST.get('email') or '').strip()
        password = (request.POST.get('password') or '').strip()
        if email and password:
            request.session[session_key_failures] = int(request.session.get(session_key_failures, 0)) + 1
        messages.error(request, 'Неверный email или пароль.')
    else:
        form = EmailLoginForm(request=request)
    failures = int(request.session.get(session_key_failures, 0))
    show_forgot_password = failures >= LOGIN_FAILURES_BEFORE_FORGOT_PASSWORD
    return render(
        request,
        'store/login.html',
        {'form': form, 'show_forgot_password': show_forgot_password},
    )


class RegisterView(CreateView):
    """Регистрация пользователя."""
    form_class = CustomerRegistrationForm
    template_name = 'store/register.html'
    success_url = reverse_lazy('store:account')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        _merge_cart_on_login(self.request)
        messages.success(self.request, 'Регистрация успешна. Добро пожаловать!')
        return redirect(self.success_url)


class AccountView(LoginRequiredMixin, TemplateView):
    """Личный кабинет."""
    template_name = 'store/account.html'
    login_url = reverse_lazy('store:login')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        status_filter = (self.request.GET.get('status') or '').strip()
        date_from = (self.request.GET.get('date_from') or '').strip()
        date_to = (self.request.GET.get('date_to') or '').strip()
        orders_qs = Order.objects.filter(customer=self.request.user).prefetch_related('items').order_by('-created_at')
        if status_filter:
            orders_qs = orders_qs.filter(status=status_filter)
        if date_from:
            orders_qs = orders_qs.filter(created_at__date__gte=date_from)
        if date_to:
            orders_qs = orders_qs.filter(created_at__date__lte=date_to)
        paginator = Paginator(orders_qs, 6)
        page_obj = paginator.get_page(self.request.GET.get('page'))
        context['orders'] = page_obj.object_list
        context['page_obj'] = page_obj
        context['is_paginated'] = page_obj.has_other_pages()
        context['status_filter'] = status_filter
        context['date_from'] = date_from
        context['date_to'] = date_to
        context['status_choices'] = Order.STATUS_CHOICES
        return context


@require_POST
def cancel_order_view(request, order_id):
    """Отмена заказа пользователем, если заказ ещё не ушёл в сборку/доставку."""
    if not request.user.is_authenticated:
        messages.warning(request, 'Войдите в аккаунт.')
        return redirect('store:login')
    order = get_object_or_404(Order, id=order_id, customer=request.user)
    if order.status in ('new', 'paid', 'processing'):
        order.status = 'cancelled'
        order.save(update_fields=['status'])
        messages.success(request, f'Заказ #{order.id} отменён.')
    else:
        messages.warning(request, 'Этот заказ уже нельзя отменить.')
    return redirect('store:account')


def profile_edit_view(request):
    """Редактирование профиля."""
    if not request.user.is_authenticated:
        return redirect('store:login')
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён.')
            return redirect('store:account')
        messages.warning(request, 'Проверьте данные.')
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, 'store/profile_edit.html', {'form': form})
