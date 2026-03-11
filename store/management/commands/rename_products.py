"""
Переименование товаров по списку.
python manage.py rename_products
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify
from store.models import Product

# старое название → новое название
RENAMES = {
    'Яблоки Голден': 'Яблоки красные',
    'Свиная вырезка': 'Свиной стейк',
    'Пицца маргарита': 'Пицца замороженная',
    'Йогурт натуральный': 'Йогурт клубничный',
    'Компот вишнёвый': 'Сок вишнёвый',
    'Виноград красный': 'Виноград',
    'Гречка ядрица': 'Гречка',
}


class Command(BaseCommand):
    help = 'Переименовывает указанные товары'

    def handle(self, *args, **options):
        for old_name, new_name in RENAMES.items():
            try:
                p = Product.objects.get(name=old_name)
                p.name = new_name
                p.slug = slugify(new_name, allow_unicode=True)
                # проверка уникальности slug
                base_slug = p.slug
                c = 0
                while Product.objects.filter(slug=p.slug).exclude(pk=p.pk).exists():
                    c += 1
                    p.slug = f"{base_slug}-{c}"
                p.save()
                self.stdout.write(self.style.SUCCESS(f'  {old_name} -> {new_name}'))
            except Product.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'  Товар не найден: {old_name}'))
        self.stdout.write(self.style.SUCCESS('\nГотово.'))
