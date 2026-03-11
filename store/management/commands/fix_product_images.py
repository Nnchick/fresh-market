"""
Обновляет пути к изображениям товаров, чтобы они соответствовали
фактическим файлам в media/products/ (имена без суффикса -N).
python manage.py fix_product_images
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
        products = Product.objects.all()
        updated = 0
        for p in products:
            fname = slugify_filename(p.name) + '.png'
            new_path = f'products/{fname}'
            if p.image != new_path:
                p.image = new_path
                p.save(update_fields=['image'])
                updated += 1
                self.stdout.write(f'  {p.name} -> {new_path}')
        self.stdout.write(self.style.SUCCESS(f'\nОбновлено: {updated} товаров.'))
        self.stdout.write('Перезапустите сервер и проверьте каталог.')
