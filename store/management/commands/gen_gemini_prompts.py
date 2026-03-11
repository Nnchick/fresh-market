"""
Генерирует промпты для Google Gemini для всех товаров.
python manage.py gen_gemini_prompts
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


def slugify_filename(name):
    """Транслит + дефисы + .png"""
    s = name.lower().replace(' ', '-').replace('.', '-').replace('%', '')
    res = []
    for c in s:
        if c in CYR_LAT:
            res.append(CYR_LAT[c])
        elif c in 'abcdefghijklmnopqrstuvwxyz0123456789-':
            res.append(c)
    s = re.sub(r'-+', '-', ''.join(res)).strip('-')
    return f"{s[:35]}.png" if s else "product.png"


def build_gemini_prompt(product):
    """
    Создаёт промпт для Gemini по шаблону с особыми правилами
    для молочных, мясных, консервов, хлеба, заморозки, сладостей.
    """
    name = product.name
    base = "professional studio product photography of {}, {}, fresh appetizing food, clean pure white background, commercial e-commerce style, soft studio lighting, sharp focus, high resolution 8k, realistic details, appetizing texture, no text on image, no people --ar 1:1"

    # Специальные правила
    prompts_map = {
        'Молоко 3.2%': ('fresh milk 3.2% in a plastic bottle', 'dairy bottle product shot'),
        'Творог 9%': ('cottage cheese 9% in a plastic container', 'fresh dairy product'),
        'Кефир 1%': ('kefir 1% in a plastic bottle', 'fermented milk drink'),
        'Сыр российский': ('russian semi-hard cheese, sliced piece', 'cheese product shot'),
        'Йогурт натуральный': ('natural yogurt in a plastic cup', 'fresh dairy snack'),
        'Сметана 20%': ('sour cream 20% in a plastic container', 'dairy product shot'),
        'Сливки 33%': ('cream 33% in a plastic carton', 'dairy carton product'),
        'Масло сливочное': ('butter block on white plate', 'dairy product shot'),
        'Ряженка 4%': ('ryazhenka 4% fermented baked milk in a glass bottle', 'dairy product'),
        'Куриная грудка': ('raw chicken breast fillet', 'fresh poultry product'),
        'Говядина вырезка': ('beef tenderloin, raw premium cut', 'fresh meat product'),
        'Свиная вырезка': ('pork tenderloin, raw premium cut', 'fresh meat product'),
        'Колбаса докторская': ('sliced doctor sausage doktorskaya', 'cooked sausage product'),
        'Фарш говяжий': ('ground beef in packaging', 'fresh minced meat'),
        'Куриные окорочка': ('chicken drumsticks, raw poultry', 'fresh meat product'),
        'Пельмени домашние': ('homemade pelmeni dumplings on plate', 'frozen dumplings product'),
        'Бекон копчёный': ('sliced smoked bacon strips', 'cured meat product'),
        'Горошек зелёный консервированный': ('canned green peas in an opened metal tin can, bright green peas visible inside, classic green label', 'canned food product shot'),
        'Томатная паста': ('tomato paste in a glass jar, opened, red paste visible', 'canned food product'),
        'Масло подсолнечное': ('sunflower oil in a transparent bottle', 'cooking oil product'),
        'Сахар песок': ('white granulated sugar in a paper bag or bowl', 'pantry staple'),
        'Соль поваренная': ('table salt in a cardboard pack', 'pantry staple'),
        'Хлеб белый': ('fresh white bread loaf', 'bakery product shot'),
        'Хлеб бородинский': ('sliced Borodinsky rye bread', 'bakery product shot'),
        'Батон нарезной': ('sliced white loaf baton', 'bakery product shot'),
        'Булочки с изюмом': ('raisin buns, soft bakery', 'bakery product shot'),
        'Слойка с яблоком': ('apple strudel puff pastry', 'bakery product shot'),
        'Рис круглый': ('round white rice grains in a pack', 'grain product'),
        'Макароны спагетти': ('spaghetti pasta in a package', 'pasta product'),
        'Гречка ядрица': ('buckwheat groats in a pack', 'grain product'),
        'Овсянка хлопья': ('oatmeal flakes in a pack', 'grain product'),
        'Сок апельсиновый': ('orange juice in a glass bottle', 'beverage product'),
        'Вода минеральная': ('mineral water in a plastic bottle', 'beverage product'),
        'Чай чёрный': ('black tea in a cardboard box, tea leaves visible', 'beverage product'),
        'Кофе молотый': ('ground coffee in a pack', 'beverage product'),
        'Компот вишнёвый': ('cherry compote in a glass jar', 'beverage product'),
        'Квас домашний': ('homemade kvass in a plastic bottle', 'beverage product'),
        'Помидоры': ('fresh ripe tomatoes', 'fresh produce'),
        'Яблоки Голден': ('Golden apples, fresh fruit', 'fresh produce'),
        'Картофель': ('fresh potatoes', 'fresh produce'),
        'Огурцы свежие': ('fresh green cucumbers', 'fresh produce'),
        'Морковь': ('fresh carrots', 'fresh produce'),
        'Бананы': ('fresh yellow bananas', 'fresh produce'),
        'Лук репчатый': ('fresh onions', 'fresh produce'),
        'Апельсины': ('fresh oranges', 'fresh produce'),
        'Капуста белокочанная': ('white cabbage head', 'fresh produce'),
        'Виноград красный': ('red grapes, fresh fruit', 'fresh produce'),
        'Шоколад молочный': ('milk chocolate bar', 'sweet treat product'),
        'Печенье овсяное': ('oat cookies in a pack', 'sweet treat product'),
        'Вафли с кремом': ('cream wafers in a pack', 'sweet treat product'),
        'Мёд натуральный': ('natural honey in a glass jar', 'sweet treat product'),
        'Овощи ассорти': ('frozen vegetable mix in a plastic bag', 'frozen food product'),
        'Пицца маргарита': ('margherita pizza, frozen product on plate', 'frozen food product'),
        'Блинчики с творогом': ('cottage cheese blinis, frozen pancakes', 'frozen food product'),
        'Мороженое пломбир': ('plombir ice cream in a pack', 'frozen food product'),
    }

    if name in prompts_map:
        subject, details = prompts_map[name]
    else:
        # Fallback: generic translation
        trans = {
            'молоко': 'milk', 'творог': 'cottage cheese', 'кефир': 'kefir', 'сыр': 'cheese',
            'йогурт': 'yogurt', 'сметана': 'sour cream', 'сливки': 'cream', 'масло': 'butter',
            'ряженка': 'ryazhenka', 'грудка': 'breast', 'вырезка': 'tenderloin', 'колбаса': 'sausage',
            'фарш': 'ground meat', 'окорочка': 'drumsticks', 'пельмени': 'dumplings', 'бекон': 'bacon',
            'горошек': 'peas', 'паста': 'paste', 'сахар': 'sugar', 'соль': 'salt', 'хлеб': 'bread',
            'батон': 'loaf', 'булочки': 'buns', 'слойка': 'strudel', 'рис': 'rice', 'макароны': 'pasta',
            'гречка': 'buckwheat', 'овсянка': 'oatmeal', 'сок': 'juice', 'вода': 'water',
            'чай': 'tea', 'кофе': 'coffee', 'компот': 'compote', 'квас': 'kvass',
            'помидоры': 'tomatoes', 'яблоки': 'apples', 'картофель': 'potatoes', 'огурцы': 'cucumbers',
            'морковь': 'carrots', 'бананы': 'bananas', 'лук': 'onion', 'апельсины': 'oranges',
            'капуста': 'cabbage', 'виноград': 'grapes', 'шоколад': 'chocolate', 'печенье': 'cookies',
            'вафли': 'wafers', 'мёд': 'honey', 'овощи': 'vegetables', 'пицца': 'pizza',
            'блинчики': 'blinis', 'мороженое': 'ice cream',
        }
        words = name.lower().split()
        en_parts = [trans.get(w, w) for w in words]
        subject = ' '.join(en_parts)
        details = 'fresh food product'

    return base.format(subject, details)


class Command(BaseCommand):
    help = 'Генерирует промпты Google Gemini для всех товаров'

    def handle(self, *args, **options):
        products = Product.objects.all().order_by('category__slug', 'name')
        rows = []
        for i, p in enumerate(products, 1):
            fname = slugify_filename(p.name)
            prompt = build_gemini_prompt(p)
            rows.append((i, p.name, fname, prompt))

        # Markdown table
        self.stdout.write('\n## Промпты для Gemini — «Свежий Рынок»\n')
        self.stdout.write('| № | Название товара (русское) | Имя файла .png | Готовый промпт для Gemini (полный) |')
        self.stdout.write('|---|---------------------------|----------------|--------------------------------------|')
        for num, name, fname, prompt in rows:
            name_esc = name.replace('|', '\\|')
            prompt_esc = prompt.replace('|', '\\|').replace('\n', ' ')
            self.stdout.write(f'| {num} | {name_esc} | {fname} | {prompt_esc} |')

        self.stdout.write('\n---\n')
        self.stdout.write('## Инструкция\n\n')
        self.stdout.write('### Как использовать в gemini.google.com\n')
        self.stdout.write('1. Перейдите на gemini.google.com\n')
        self.stdout.write('2. Скопируйте промпт из таблицы, вставьте в поле чата, нажмите Enter\n')
        self.stdout.write('3. Скачайте лучший вариант изображения как PNG\n')
        self.stdout.write('4. Переименуйте файл в соответствующее имя из колонки «Имя файла .png»\n\n')
        self.stdout.write('### Куда класть файлы\n')
        self.stdout.write('Поместите PNG-файлы в папку: **`media/products/`**\n\n')
        self.stdout.write('### После загрузки всех фото\n')
        self.stdout.write('Перезапустите сервер:\n')
        self.stdout.write('```\n')
        self.stdout.write('python manage.py runserver\n')
        self.stdout.write('```\n')
