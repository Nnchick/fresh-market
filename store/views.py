"""
Views приложения store — «Свежий Рынок».
"""

from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.generic import ListView, DetailView, FormView, TemplateView
from django.views.generic.edit import CreateView
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse, reverse_lazy
from django.db.models import Q, Count

from .models import Product, Category, Order, OrderItem, Subscriber, ProductReview, CallbackRequest, News, Banner
from .forms import CustomerRegistrationForm, CheckoutForm, AddToCartForm, ProductReviewForm, ProfileEditForm
from .utils import send_order_notification


def search_autocomplete(request):
    """API для автодополнения поиска."""
    q = request.GET.get('q', '').strip()[:50]
    if len(q) < 2:
        return JsonResponse({'results': []})
    products = Product.objects.filter(
        is_available=True, stock__gt=0,
        name__icontains=q
    ).select_related('category')[:8]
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
        return context


class CatalogView(ListView):
    """Каталог товаров с фильтрами."""
    model = Product
    template_name = 'store/catalog.html'
    context_object_name = 'products'
    paginate_by = 12

    def get_queryset(self):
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

        search = self.request.GET.get('q')
        if search:
            qs = qs.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )

        order = self.request.GET.get('order', 'name')
        if order == 'price_asc':
            qs = qs.order_by('price')
        elif order == 'price_desc':
            qs = qs.order_by('-price')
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

    if not request.session.session_key:
        request.session.create()
    cart = request.session.get('cart', {})
    key = str(product.id)
    cart[key] = str(Decimal(str(cart.get(key, 0))) + qty)
    request.session['cart'] = cart
    request.session.modified = True
    request.session.save()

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
            cart = request.session.get('cart', {})
            cart.pop(str(product_id), None)
            request.session['cart'] = cart
            request.session.modified = True
            request.session.save()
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
        cart = request.session.get('cart', {})
        cart[str(product_id)] = str(qty)
        request.session['cart'] = cart
        request.session.modified = True
        request.session.save()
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
    cart = request.session.get('cart', {})
    cart.pop(str(product_id), None)
    request.session['cart'] = cart
    request.session.modified = True
    request.session.save()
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


def favorites_view(request):
    """Страница избранного."""
    return render(request, 'store/favorites.html')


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
            messages.warning(request, 'Укажите имя и телефон.')
    return redirect(request.META.get('HTTP_REFERER', reverse('store:index')))


def newsletter_subscribe(request):
    """Подписка на рассылку."""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if email and '@' in email:
            Subscriber.objects.get_or_create(email=email)
            messages.success(request, 'Спасибо за подписку!')
        else:
            messages.warning(request, 'Введите корректный email.')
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
    cart = request.session.get('cart', {})
    for item in order.items.select_related('product').all():
        if item.product.is_available and item.product.stock > 0:
            key = str(item.product.id)
            old = Decimal(str(cart.get(key, 0)))
            new_qty = min(old + item.quantity, Decimal(str(item.product.stock)))
            cart[key] = str(new_qty)
    request.session['cart'] = cart
    request.session.modified = True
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
    cart = request.session.get('cart', {})
    if not cart:
        messages.warning(request, 'Корзина пуста.')
        return redirect('store:catalog')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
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
            promo = form.cleaned_data.get('promo_code', '').strip().upper()
            promo_code = getattr(settings, 'PROMO_CODE', 'SALE10')
            promo_discount = getattr(settings, 'PROMO_DISCOUNT', 10)
            if promo and promo == str(promo_code).upper():
                total = total * (100 - promo_discount) / 100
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

            request.session['cart'] = {}
            request.session.modified = True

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
            }
        form = CheckoutForm(initial=initial)

    return render(request, 'store/checkout.html', {'form': form})


def order_success_view(request, order_id):
    """Страница успешного заказа."""
    order = get_object_or_404(Order, id=order_id)
    if request.user.is_authenticated and order.customer != request.user:
        if not order.session_key or order.session_key != request.session.session_key:
            messages.warning(request, 'Заказ не найден.')
            return redirect('store:index')
    return render(request, 'store/order_success.html', {'order': order})


class RegisterView(CreateView):
    """Регистрация пользователя."""
    form_class = CustomerRegistrationForm
    template_name = 'store/register.html'
    success_url = reverse_lazy('store:account')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, 'Регистрация успешна. Добро пожаловать!')
        return redirect(self.success_url)


class AccountView(LoginRequiredMixin, TemplateView):
    """Личный кабинет."""
    template_name = 'store/account.html'
    login_url = reverse_lazy('store:login')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['orders'] = Order.objects.filter(customer=self.request.user).prefetch_related('items')
        return context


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
