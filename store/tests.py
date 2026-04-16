"""
Тесты приложения store — «Свежий Рынок».
Тесты моделей и utils (view-тесты могут падать на Python 3.14 из-за copy/context).
"""

from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from .models import Category, Product, Customer, Order, News, UserCartItem


class ProductModelTest(TestCase):
    """Тесты модели Product."""

    def setUp(self):
        self.cat = Category.objects.create(name='Овощи', slug='ovoshchi')
        self.prod = Product.objects.create(
            name='Картофель',
            slug='kartofel',
            category=self.cat,
            price=Decimal('50.00'),
            discount=10,
            stock=100,
        )

    def test_get_price_with_discount(self):
        self.assertEqual(self.prod.get_price_with_discount(), Decimal('45.00'))

    def test_slug_auto_generated(self):
        p = Product.objects.create(name='Morkovka', category=self.cat, price=Decimal('30'))
        self.assertTrue(len(p.slug) > 0)
        self.assertEqual(p.slug, 'morkovka')


class NewsModelTest(TestCase):
    """Тесты модели News."""

    def test_news_slug_auto(self):
        n = News.objects.create(title='Тестовая новость', excerpt='Кратко', text='Полный текст')
        self.assertTrue(n.slug)


class UtilsTest(TestCase):
    """Тесты utils."""

    def test_send_order_notification_no_crash(self):
        from .utils import send_order_notification
        u = Customer.objects.create_user('testuser', 'test@test.ru', 'pass')
        o = Order.objects.create(
            customer=u,
            first_name='Ivan',
            last_name='Ivanov',
            email='ivan@mail.ru',
            phone='+79001234567',
            address='ul. Test 1',
            subtotal=Decimal('500'),
            delivery_cost=Decimal('250'),
            total=Decimal('750'),
        )
        send_order_notification(o)


class CheckoutAndApiFlowTest(TestCase):
    """Ключевые e2e-сценарии: checkout и API заказов."""

    def setUp(self):
        self.category = Category.objects.create(name='Молочка', slug='molochka')
        self.product = Product.objects.create(
            name='Молоко 3.2%',
            slug='moloko-3-2',
            category=self.category,
            price=Decimal('100.00'),
            stock=20,
            is_available=True,
            unit='l',
        )
        self.user = Customer.objects.create_user(
            username='test@example.com',
            email='test@example.com',
            password='Testpass123',
            first_name='Илья',
        )

    def test_checkout_requires_authentication(self):
        response = self.client.get(reverse('store:checkout'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('store:login'), response.url)

    def test_checkout_sbp_creates_order_and_redirects_to_sbp_page(self):
        self.client.force_login(self.user)
        UserCartItem.objects.create(user=self.user, product=self.product, quantity=2)
        response = self.client.post(
            reverse('store:checkout'),
            data={
                'first_name': 'Илья',
                'last_name': 'Иванов',
                'email': 'test@example.com',
                'phone': '+79097508571',
                'address': 'г. Ессентуки, ул. Тест, 1',
                'delivery_method': 'delivery',
                'delivery_date': '2099-01-01',
                'delivery_time_slot': 'asap',
                'payment_method': 'sbp',
                'comment': 'Тестовый заказ',
                'promo_code': 'sale',
            },
            follow=False
        )
        self.assertEqual(response.status_code, 302)
        order = Order.objects.filter(customer=self.user).latest('id')
        self.assertEqual(order.payment_method, 'sbp')
        self.assertTrue(order.payment_reference)
        self.assertIsNotNone(order.sbp_expires_at)
        self.assertIn(reverse('store:sbp_payment', args=[order.id]), response.url)

    def test_api_orders_returns_extended_fields(self):
        order = Order.objects.create(
            customer=self.user,
            first_name='Илья',
            last_name='Иванов',
            email='test@example.com',
            phone='+79097508571',
            address='Тест',
            payment_method='sbp',
            delivery_method='pickup',
            subtotal=Decimal('100.00'),
            delivery_cost=Decimal('0.00'),
            total=Decimal('100.00'),
            status='paid',
        )
        token, _ = Token.objects.get_or_create(user=self.user)
        response = self.client.get(
            '/api/v1/orders/',
            HTTP_AUTHORIZATION=f'Token {token.key}'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['id'], order.id)
        self.assertIn('status_display', data[0])
        self.assertIn('payment_method_display', data[0])
        self.assertIn('delivery_method_display', data[0])
