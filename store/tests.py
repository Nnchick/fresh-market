"""
Тесты приложения store — «Свежий Рынок».
Тесты моделей и utils (view-тесты могут падать на Python 3.14 из-за copy/context).
"""

from decimal import Decimal
from django.test import TestCase
from .models import Category, Product, Customer, Order, News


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
