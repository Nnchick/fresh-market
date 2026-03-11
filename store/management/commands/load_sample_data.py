"""
Команда для загрузки тестовых данных.
python manage.py load_sample_data
"""

from django.core.management.base import BaseCommand
from store.models import Category, Product


class Command(BaseCommand):
    help = 'Загружает тестовые категории и товары'

    def handle(self, *args, **options):
        categories_data = [
            (1, 'molochka', 'Молочка', 'Молоко, сыр, творог, кефир, йогурты'),
            (2, 'myaso', 'Мясо', 'Мясо, птица, колбасы, полуфабрикаты'),
            (3, 'ovoschi-frukty', 'Овощи и фрукты', 'Свежие овощи и фрукты'),
            (4, 'krupy-makaron', 'Крупы и макароны', 'Рис, гречка, овсянка, макаронные изделия'),
            (5, 'maslo', 'Масло', 'Растительное масло'),
            (6, 'konservy', 'Консервы', 'Томатная паста, консервы, горошек'),
            (7, 'sahar-sol-specii', 'Соль, сахар, перец', 'Соль, сахар, перец и приправы'),
            (8, 'hleb', 'Хлеб и выпечка', 'Хлеб, булки, пироги'),
            (9, 'napitki', 'Напитки', 'Соки, вода, чай, кофе'),
            (10, 'zamorozka', 'Замороженные продукты', 'Замороженные овощи, полуфабрикаты'),
            (11, 'sladosti', 'Сладости', 'Шоколад, печенье, конфеты'),
        ]

        for order, slug, name, desc in categories_data:
            cat, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={'name': name, 'description': desc, 'order': order}
            )
            self.stdout.write(f'Категория: {cat.name}')

        products_data = [
            # Молочка (cat, name, price, unit, discount%)
            ('molochka', 'Молоко 3.2%', 89.90, 'l', 0),
            ('molochka', 'Творог 9%', 199.00, 'kg', 10),
            ('molochka', 'Кефир 1%', 65.00, 'l', 0),
            ('molochka', 'Сыр российский', 549.00, 'kg', 5),
            ('molochka', 'Йогурт натуральный', 79.00, 'pcs', 15),
            ('molochka', 'Сметана 20%', 129.00, 'kg', 0),
            ('molochka', 'Сливки 33%', 189.00, 'l', 0),
            ('molochka', 'Масло сливочное', 399.00, 'kg', 10),
            ('molochka', 'Ряженка 4%', 72.00, 'l', 0),
            # Мясо
            ('myaso', 'Куриная грудка', 349.00, 'kg', 0),
            ('myaso', 'Говядина вырезка', 699.00, 'kg', 5),
            ('myaso', 'Свиная вырезка', 449.00, 'kg', 0),
            ('myaso', 'Колбаса докторская', 399.00, 'kg', 10),
            ('myaso', 'Фарш говяжий', 429.00, 'kg', 0),
            ('myaso', 'Куриные окорочка', 249.00, 'kg', 15),
            ('myaso', 'Пельмени домашние', 299.00, 'kg', 0),
            ('myaso', 'Бекон копчёный', 649.00, 'kg', 0),
            # Овощи и фрукты
            ('ovoschi-frukty', 'Помидоры', 159.00, 'kg', 0),
            ('ovoschi-frukty', 'Яблоки Голден', 129.00, 'kg', 20),
            ('ovoschi-frukty', 'Картофель', 49.90, 'kg', 0),
            ('ovoschi-frukty', 'Огурцы свежие', 149.00, 'kg', 0),
            ('ovoschi-frukty', 'Морковь', 39.90, 'kg', 0),
            ('ovoschi-frukty', 'Бананы', 89.00, 'kg', 10),
            ('ovoschi-frukty', 'Лук репчатый', 35.00, 'kg', 0),
            ('ovoschi-frukty', 'Апельсины', 149.00, 'kg', 15),
            ('ovoschi-frukty', 'Капуста белокочанная', 29.90, 'kg', 0),
            ('ovoschi-frukty', 'Виноград красный', 299.00, 'kg', 10),
            # Крупы и макароны
            ('krupy-makaron', 'Рис круглый', 89.00, 'kg', 0),
            ('krupy-makaron', 'Макароны спагетти', 65.00, 'kg', 15),
            ('krupy-makaron', 'Гречка ядрица', 79.00, 'kg', 0),
            ('krupy-makaron', 'Овсянка хлопья', 69.00, 'kg', 10),
            # Масло
            ('maslo', 'Масло подсолнечное', 129.00, 'l', 0),
            # Консервы
            ('konservy', 'Томатная паста', 89.00, 'kg', 0),
            ('konservy', 'Горошек зелёный консервированный', 65.00, 'pcs', 0),
            # Сахар, соль, специи
            ('sahar-sol-specii', 'Сахар песок', 59.00, 'kg', 0),
            ('sahar-sol-specii', 'Соль поваренная', 25.00, 'kg', 0),
            # Хлеб и выпечка
            ('hleb', 'Хлеб белый', 45.00, 'pcs', 0),
            ('hleb', 'Хлеб бородинский', 52.00, 'pcs', 10),
            ('hleb', 'Батон нарезной', 38.00, 'pcs', 0),
            ('hleb', 'Булочки с изюмом', 35.00, 'pcs', 0),
            ('hleb', 'Слойка с яблоком', 55.00, 'pcs', 15),
            # Напитки
            ('napitki', 'Сок апельсиновый', 129.00, 'l', 20),
            ('napitki', 'Вода минеральная', 45.00, 'l', 0),
            ('napitki', 'Чай чёрный', 199.00, 'kg', 0),
            ('napitki', 'Кофе молотый', 449.00, 'kg', 10),
            ('napitki', 'Компот вишнёвый', 89.00, 'l', 0),
            ('napitki', 'Квас домашний', 79.00, 'l', 15),
            # Заморозка
            ('zamorozka', 'Овощи ассорти', 149.00, 'kg', 0),
            ('zamorozka', 'Пицца маргарита', 199.00, 'pcs', 25),
            ('zamorozka', 'Блинчики с творогом', 129.00, 'kg', 0),
            ('zamorozka', 'Мороженое пломбир', 89.00, 'kg', 20),
            # Сладости
            ('sladosti', 'Шоколад молочный', 99.00, 'pcs', 15),
            ('sladosti', 'Печенье овсяное', 89.00, 'kg', 0),
            ('sladosti', 'Вафли с кремом', 79.00, 'kg', 10),
            ('sladosti', 'Мёд натуральный', 399.00, 'kg', 5),
        ]

        for i, (cat_slug, name, price, unit, discount) in enumerate(products_data):
            try:
                cat = Category.objects.get(slug=cat_slug)
            except Category.DoesNotExist:
                continue
            slug_base = "".join(c for c in name.lower().replace(' ', '-').replace('.', '').replace('%', '') if c.isalnum() or c == '-')[:40]
            slug = f"{slug_base}-{i}"
            prod, created = Product.objects.update_or_create(
                slug=slug,
                defaults={
                    'name': name,
                    'category': cat,
                    'price': price,
                    'unit': unit,
                    'discount': discount,
                    'stock': 100,
                    'description': f'Свежий товар: {name}',
                }
            )
            self.stdout.write(f'Товар: {prod.name}')

        Category.objects.filter(slug='bakaleya').delete()

        self.stdout.write(self.style.SUCCESS('Тестовые данные загружены.'))
