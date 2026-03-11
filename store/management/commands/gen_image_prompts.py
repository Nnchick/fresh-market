"""
Генерирует промпты для Leonardo.ai для всех товаров.
python manage.py gen_image_prompts
"""

import re
from django.core.management.base import BaseCommand
from store.models import Product

CYR_LAT = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'ж': 'zh', 'з': 'z',
    'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
    'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}

# Русское название → английское для промпта
NAME_EN = {
    'Молоко 3.2%': 'milk 3.2% fat',
    'Творог 9%': 'cottage cheese 9% fat',
    'Кефир 1%': 'kefir 1% fat',
    'Сыр российский': 'russian cheese',
    'Йогурт натуральный': 'natural yogurt',
    'Сметана 20%': 'sour cream 20%',
    'Сливки 33%': 'cream 33%',
    'Масло сливочное': 'butter',
    'Ряженка 4%': 'ryazhenka fermented milk',
    'Куриная грудка': 'chicken breast',
    'Говядина вырезка': 'beef tenderloin',
    'Свиная вырезка': 'pork tenderloin',
    'Колбаса докторская': 'doktorskaya sausage',
    'Фарш говяжий': 'ground beef',
    'Куриные окорочка': 'chicken drumsticks',
    'Пельмени домашние': 'homemade dumplings pelmeni',
    'Бекон копчёный': 'smoked bacon',
    'Помидоры': 'tomatoes',
    'Яблоки Голден': 'Golden apples',
    'Картофель': 'potatoes',
    'Огурцы свежие': 'fresh cucumbers',
    'Морковь': 'carrots',
    'Бананы': 'bananas',
    'Лук репчатый': 'onions',
    'Апельсины': 'oranges',
    'Капуста белокочанная': 'white cabbage',
    'Виноград красный': 'red grapes',
    'Рис круглый': 'round rice',
    'Макароны спагетти': 'spaghetti pasta',
    'Гречка ядрица': 'buckwheat groats',
    'Овсянка хлопья': 'oatmeal flakes',
    'Масло подсолнечное': 'sunflower oil',
    'Томатная паста': 'tomato paste',
    'Горошек зелёный консервированный': 'canned green peas',
    'Сахар песок': 'sugar',
    'Соль поваренная': 'table salt',
    'Хлеб белый': 'white bread',
    'Хлеб бородинский': 'Borodinsky rye bread',
    'Батон нарезной': 'sliced white loaf',
    'Булочки с изюмом': 'raisin buns',
    'Слойка с яблоком': 'apple strudel',
    'Сок апельсиновый': 'orange juice',
    'Вода минеральная': 'mineral water',
    'Чай чёрный': 'black tea',
    'Кофе молотый': 'ground coffee',
    'Компот вишнёвый': 'cherry compote',
    'Квас домашний': 'homemade kvass',
    'Овощи ассорти': 'mixed frozen vegetables',
    'Пицца маргарита': 'margherita pizza',
    'Блинчики с творогом': 'cottage cheese blinis',
    'Мороженое пломбир': 'plombir ice cream',
    'Шоколад молочный': 'milk chocolate bar',
    'Печенье овсяное': 'oatmeal cookies',
    'Вафли с кремом': 'cream wafers',
    'Мёд натуральный': 'natural honey',
}

CATEGORY_EN = {
    'Молочка': 'dairy product',
    'Мясо': 'meat product',
    'Овощи и фрукты': 'fresh produce',
    'Крупы и макароны': 'grain product',
    'Масло': 'cooking oil',
    'Консервы': 'pantry staple',
    'Хлеб и выпечка': 'bakery product',
    'Напитки': 'beverage',
    'Замороженные продукты': 'frozen food',
    'Сладости': 'sweet treat',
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
    return s[:35] if s else 'product'


def get_english_name(name):
    return NAME_EN.get(name, name)


def get_category_en(cat_name):
    return CATEGORY_EN.get(cat_name, 'food product')


def build_prompt(product):
    name_en = get_english_name(product.name)
    cat_en = get_category_en(product.category.name)
    return (
        f"professional studio product photography of {name_en}, "
        f"fresh appetizing {cat_en}, clean white background, "
        f"commercial food photography, high resolution, realistic lighting, "
        f"appetizing details, 8k quality, food commercial shot --ar 1:1 --v 5 --stylize 250"
    )


class Command(BaseCommand):
    help = 'Генерирует промпты Leonardo.ai для всех товаров'

    def handle(self, *args, **options):
        products = Product.objects.all().order_by('category__slug', 'name')
        rows = []
        for i, p in enumerate(products, 1):
            base = slugify_filename(p.name)
            # Убираем возможный суффикс -N из slug если он есть
            fname = f"{base}.png"
            prompt = build_prompt(p)
            rows.append((i, p.name, fname, prompt))

        # Markdown table
        self.stdout.write('\n## Промпты для генерации изображений товаров\n')
        self.stdout.write('| № | Название товара | Имя файла | Готовый промпт для Leonardo.ai |')
        self.stdout.write('|---|-----------------|-----------|----------------------------------|')
        for num, name, fname, prompt in rows:
            name_esc = name.replace('|', '\\|')
            prompt_esc = prompt.replace('|', '\\|').replace('\n', ' ')
            self.stdout.write(f'| {num} | {name_esc} | {fname} | {prompt_esc} |')

        self.stdout.write('\n---\n')
        self.stdout.write('## Инструкция\n\n')
        self.stdout.write('### Leonardo.ai\n')
        self.stdout.write('1. Перейдите на leonardo.ai\n')
        self.stdout.write('2. Выберите модель: **Leonardo Vision XL** или **Alchemy**\n')
        self.stdout.write('3. Параметры: Aspect Ratio 1:1, Stylize 250\n')
        self.stdout.write('4. Вставьте промпт из таблицы и сгенерируйте изображение\n')
        self.stdout.write('5. Скачайте результат и переименуйте в соответствующее имя файла\n\n')
        self.stdout.write('### Размещение файлов\n')
        self.stdout.write('Поместите PNG-файлы в папку: `media/products/`\n\n')
        self.stdout.write('### Просмотр на сайте\n')
        self.stdout.write('```\n')
        self.stdout.write('python manage.py runserver 8001\n')
        self.stdout.write('```\n')
        self.stdout.write('Откройте http://localhost:8001/catalog/\n')
        self.stdout.write('Обновите товары в админке, указав правильные файлы изображений.\n')
