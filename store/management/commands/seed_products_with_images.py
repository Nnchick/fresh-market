"""
Команда для создания всех товаров с изображениями.
python manage.py seed_products_with_images

Перед запуском: создайте папку media/products/ и скачайте изображения по таблице в конце вывода.
"""

import re
from decimal import Decimal
from django.core.management.base import BaseCommand
from store.models import Category, Product, OrderItem


CYR_LAT = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'ж': 'zh', 'з': 'z',
    'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
    'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}

def slugify_filename(name):
    s = name.lower().replace(' ', '-').replace('.', '-').replace('%', '')
    res = []
    for c in s:
        if c in CYR_LAT:
            res.append(CYR_LAT[c])
        elif c in 'abcdefghijklmnopqrstuvwxyz0123456789-':
            res.append(c)
    s = re.sub(r'-+', '-', ''.join(res)).strip('-')
    return s[:28] if s else 'product'


def search_query(name, img_name):
    q = {
        'moloko': 'milk bottle product', 'tvorog': 'cottage cheese fresh',
        'kefir': 'kefir drink', 'syr': 'russian cheese',
        'yogurt': 'natural yogurt', 'smetana': 'sour cream',
        'slivki': 'cream 33', 'maslo': 'butter block',
        'ryazhenka': 'ryazhenka fermented milk',
        'kurinaya': 'chicken breast raw', 'govyadina': 'beef steak',
        'svinaya': 'pork fillet', 'kolbasa': 'doktorskaya sausage',
        'farsh': 'ground beef', 'okorochka': 'chicken drumsticks',
        'pelmeni': 'dumplings pelmeni', 'bekon': 'bacon smoked',
        'pomidory': 'fresh tomatoes', 'yabloki': 'golden apples',
        'kartofel': 'potatoes fresh', 'ogurcy': 'fresh cucumbers',
        'morkov': 'fresh carrots', 'banany': 'fresh bananas',
        'luk': 'onion bulbs', 'apelsiny': 'oranges fresh',
        'kapusta': 'white cabbage', 'vinograd': 'red grapes',
        'ris': 'rice grains', 'makarony': 'spaghetti pasta',
        'grechka': 'buckwheat groats', 'ovsyanka': 'oatmeal',
        'tomatnaya': 'tomato paste', 'goroshek': 'canned green peas',
        'sahar': 'sugar white', 'sol': 'salt iodized',
        'hleb': 'white bread loaf', 'baton': 'sliced bread loaf',
        'bulochki': 'raisin buns', 'sloika': 'apple strudel',
        'sok': 'orange juice bottle', 'voda': 'mineral water bottle',
        'chay': 'black tea leaves', 'kofe': 'ground coffee',
        'kompot': 'cherry compote', 'kvas': 'kvass drink',
        'ovoschi': 'frozen mixed vegetables', 'picca': 'margherita pizza',
        'blinchiki': 'cottage cheese blini', 'moroženoe': 'ice cream plombir',
        'shokolad': 'milk chocolate bar', 'pechene': 'oatmeal cookies',
        'vafli': 'cream wafers', 'med': 'natural honey',
    }
    for k, v in q.items():
        if k in img_name:
            return v
    return name.replace(' ', ' product ')


class Command(BaseCommand):
    help = 'Очищает товары и создаёт все товары каталога с путями к изображениям'

    PRODUCTS = [
        ('molochka', 'Молоко 3.2%', Decimal('89.90'), 'l', 0),
        ('molochka', 'Творог 9%', Decimal('199.00'), 'kg', 10),
        ('molochka', 'Кефир 1%', Decimal('65.00'), 'l', 0),
        ('molochka', 'Сыр российский', Decimal('549.00'), 'kg', 5),
        ('molochka', 'Йогурт натуральный', Decimal('79.00'), 'pcs', 15),
        ('molochka', 'Сметана 20%', Decimal('129.00'), 'kg', 0),
        ('molochka', 'Сливки 33%', Decimal('189.00'), 'l', 0),
        ('molochka', 'Масло сливочное', Decimal('399.00'), 'kg', 10),
        ('molochka', 'Ряженка 4%', Decimal('72.00'), 'l', 0),
        ('myaso', 'Куриная грудка', Decimal('349.00'), 'kg', 0),
        ('myaso', 'Говядина вырезка', Decimal('699.00'), 'kg', 5),
        ('myaso', 'Свиная вырезка', Decimal('449.00'), 'kg', 0),
        ('myaso', 'Колбаса докторская', Decimal('399.00'), 'kg', 10),
        ('myaso', 'Фарш говяжий', Decimal('429.00'), 'kg', 0),
        ('myaso', 'Куриные окорочка', Decimal('249.00'), 'kg', 15),
        ('myaso', 'Пельмени домашние', Decimal('299.00'), 'kg', 0),
        ('myaso', 'Бекон копчёный', Decimal('649.00'), 'kg', 0),
        ('ovoschi-frukty', 'Помидоры', Decimal('159.00'), 'kg', 0),
        ('ovoschi-frukty', 'Яблоки Голден', Decimal('129.00'), 'kg', 20),
        ('ovoschi-frukty', 'Картофель', Decimal('49.90'), 'kg', 0),
        ('ovoschi-frukty', 'Огурцы свежие', Decimal('149.00'), 'kg', 0),
        ('ovoschi-frukty', 'Морковь', Decimal('39.90'), 'kg', 0),
        ('ovoschi-frukty', 'Бананы', Decimal('89.00'), 'kg', 10),
        ('ovoschi-frukty', 'Лук репчатый', Decimal('35.00'), 'kg', 0),
        ('ovoschi-frukty', 'Апельсины', Decimal('149.00'), 'kg', 15),
        ('ovoschi-frukty', 'Капуста белокочанная', Decimal('29.90'), 'kg', 0),
        ('ovoschi-frukty', 'Виноград красный', Decimal('299.00'), 'kg', 10),
        ('krupy-makaron', 'Рис круглый', Decimal('89.00'), 'kg', 0),
        ('krupy-makaron', 'Макароны спагетти', Decimal('65.00'), 'kg', 15),
        ('krupy-makaron', 'Гречка ядрица', Decimal('79.00'), 'kg', 0),
        ('krupy-makaron', 'Овсянка хлопья', Decimal('69.00'), 'kg', 10),
        ('maslo', 'Масло подсолнечное', Decimal('129.00'), 'l', 0),
        ('konservy', 'Томатная паста', Decimal('89.00'), 'kg', 0),
        ('konservy', 'Горошек зелёный консервированный', Decimal('65.00'), 'pcs', 0),
        ('sahar-sol-specii', 'Сахар песок', Decimal('59.00'), 'kg', 0),
        ('sahar-sol-specii', 'Соль поваренная', Decimal('25.00'), 'kg', 0),
        ('hleb', 'Хлеб белый', Decimal('45.00'), 'pcs', 0),
        ('hleb', 'Хлеб бородинский', Decimal('52.00'), 'pcs', 10),
        ('hleb', 'Батон нарезной', Decimal('38.00'), 'pcs', 0),
        ('hleb', 'Булочки с изюмом', Decimal('35.00'), 'pcs', 0),
        ('hleb', 'Слойка с яблоком', Decimal('55.00'), 'pcs', 15),
        ('napitki', 'Сок апельсиновый', Decimal('129.00'), 'l', 20),
        ('napitki', 'Вода минеральная', Decimal('45.00'), 'l', 0),
        ('napitki', 'Чай чёрный', Decimal('199.00'), 'kg', 0),
        ('napitki', 'Кофе молотый', Decimal('449.00'), 'kg', 10),
        ('napitki', 'Компот вишнёвый', Decimal('89.00'), 'l', 0),
        ('napitki', 'Квас домашний', Decimal('79.00'), 'l', 15),
        ('zamorozka', 'Овощи ассорти', Decimal('149.00'), 'kg', 0),
        ('zamorozka', 'Пицца маргарита', Decimal('199.00'), 'pcs', 25),
        ('zamorozka', 'Блинчики с творогом', Decimal('129.00'), 'kg', 0),
        ('zamorozka', 'Мороженое пломбир', Decimal('89.00'), 'kg', 20),
        ('sladosti', 'Шоколад молочный', Decimal('99.00'), 'pcs', 15),
        ('sladosti', 'Печенье овсяное', Decimal('89.00'), 'kg', 0),
        ('sladosti', 'Вафли с кремом', Decimal('79.00'), 'kg', 10),
        ('sladosti', 'Мёд натуральный', Decimal('399.00'), 'kg', 5),
    ]

    CATEGORIES = [
        ('molochka', 'Молочка'),
        ('myaso', 'Мясо'),
        ('ovoschi-frukty', 'Овощи и фрукты'),
        ('krupy-makaron', 'Крупы и макароны'),
        ('maslo', 'Масло'),
        ('konservy', 'Консервы'),
        ('sahar-sol-specii', 'Соль, сахар, перец'),
        ('hleb', 'Хлеб и выпечка'),
        ('napitki', 'Напитки'),
        ('zamorozka', 'Замороженные продукты'),
        ('sladosti', 'Сладости'),
    ]

    def handle(self, *args, **options):
        self.stdout.write('Очистка старых товаров...')
        OrderItem.objects.all().delete()
        Product.objects.all().delete()
        self.stdout.write(self.style.WARNING('Товары удалены.'))

        for i, (slug, name) in enumerate(self.CATEGORIES):
            Category.objects.get_or_create(slug=slug, defaults={'name': name, 'order': i + 1})

        self.stdout.write(f'Создание {len(self.PRODUCTS)} товаров...')
        rows = []

        for i, (cat_slug, name, price, unit, discount) in enumerate(self.PRODUCTS):
            cat = Category.objects.get(slug=cat_slug)
            base = slugify_filename(name)
            img_name = f"products/{base}-{i}.png"
            slug = f"{base}-{i}"

            prod = Product.objects.create(
                name=name,
                slug=slug,
                category=cat,
                price=price,
                unit=unit,
                discount=discount,
                stock=50,
                image=img_name,
                description=f'Свежий товар: {name}',
                is_available=True,
            )
            search = search_query(name, img_name)
            rows.append((name, cat.name, img_name, search))
            self.stdout.write(f'  {prod.name}')

        self.stdout.write(self.style.SUCCESS(f'\n{len(rows)} товаров созданы.\n'))
        self._print_table(rows)

    def _print_table(self, rows):
        w1, w2, w3, w4 = 38, 22, 45, 35
        sep = '+' + '-' * (w1 + 2) + '+' + '-' * (w2 + 2) + '+' + '-' * (w3 + 2) + '+' + '-' * (w4 + 2) + '+'
        self.stdout.write(sep)
        self.stdout.write(f'| {"Название товара":<{w1}} | {"Категория":<{w2}} | {"Имя файла":<{w3}} | {"Поисковый запрос":<{w4}} |')
        self.stdout.write(sep)
        for name, cat, fname, search in rows:
            self.stdout.write(f'| {name[:w1]:<{w1}} | {cat[:w2]:<{w2}} | {fname[:w3]:<{w3}} | {search[:w4]:<{w4}} |')
        self.stdout.write(sep)
        self.stdout.write('\nСкачайте изображения и поместите в media/products/')
