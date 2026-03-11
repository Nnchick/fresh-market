"""
Разделяет категорию «Масло и консервы» на «Масло» и «Консервы».
python manage.py split_maslo_konservy
"""

from django.core.management.base import BaseCommand
from store.models import Category, Product

MASLO_PRODUCTS = ['Масло подсолнечное']
KONSERVY_PRODUCTS = ['Томатная паста', 'Горошек зелёный консервированный', 'Сахар песок', 'Соль поваренная']


class Command(BaseCommand):
    help = 'Разделяет Масло и консервы на две категории'

    def handle(self, *args, **options):
        old_cat = Category.objects.filter(slug='maslo-konservy').first()
        if not old_cat:
            self.stdout.write(self.style.WARNING('Категория maslo-konservy не найдена.'))
            return

        order_maslo = old_cat.order
        order_konservy = old_cat.order + 1

        maslo_cat, _ = Category.objects.get_or_create(
            slug='maslo',
            defaults={'name': 'Масло', 'order': order_maslo}
        )
        maslo_cat.order = order_maslo
        maslo_cat.name = 'Масло'
        maslo_cat.save()

        konservy_cat, _ = Category.objects.get_or_create(
            slug='konservy',
            defaults={'name': 'Консервы', 'order': order_konservy}
        )
        konservy_cat.order = order_konservy
        konservy_cat.name = 'Консервы'
        konservy_cat.save()

        for name in MASLO_PRODUCTS:
            cnt = Product.objects.filter(category=old_cat, name=name).update(category=maslo_cat)
            if cnt:
                self.stdout.write(f'  {name} -> Масло')

        for name in KONSERVY_PRODUCTS:
            cnt = Product.objects.filter(category=old_cat, name=name).update(category=konservy_cat)
            if cnt:
                self.stdout.write(f'  {name} -> Консервы')

        old_cat.delete()
        self.stdout.write(self.style.SUCCESS('\nГотово. Масло и Консервы — отдельные категории.'))
