"""
Обновляет пути к изображениям товаров по файлам в media/products/.
Подставляет только если файл существует. Имена файлов: по названию товара (транслит) или slug.
python manage.py fix_product_images
"""

import os
import re
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from store.models import Product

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
    return s[:35] if s else 'product'


class Command(BaseCommand):
    help = 'Обновляет пути image у товаров под фактические файлы (без суффикса -N)'

    def handle(self, *args, **options):
        media_products = Path(settings.MEDIA_ROOT) / 'products'
        if not media_products.is_dir():
            self.stdout.write(self.style.WARNING(f'Папка {media_products} не найдена. Создайте её и положите туда изображения (например apelsiny.png, banany.png).'))
            return
        files = {f.name.lower(): f.name for f in media_products.iterdir() if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp')}
        products = Product.objects.all()
        updated = 0
        for p in products:
            base = slugify_filename(p.name)
            base_slug = re.sub(r'-\d+$', '', p.slug) if p.slug else base
            for candidate in (f'{base}.png', f'{base_slug}.png', f'{base}.jpg', f'{base_slug}.jpg'):
                if candidate.lower() in files:
                    new_path = f'products/{files[candidate.lower()]}'
                    if p.image != new_path:
                        p.image = new_path
                        p.save(update_fields=['image'])
                        updated += 1
                        self.stdout.write(f'  {p.name} -> {new_path}')
                    break
        self.stdout.write(self.style.SUCCESS(f'\nОбновлено: {updated} товаров.'))
        self.stdout.write('Проверьте каталог в браузере.')
