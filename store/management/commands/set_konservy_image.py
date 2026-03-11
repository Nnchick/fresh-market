"""
Присваивает категории Консервы изображение от бывшей «Масло и консервы».
Ищет файл maslo-konservy.* в media/categories/.
python manage.py set_konservy_image
"""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from store.models import Category


class Command(BaseCommand):
    help = 'Присваивает Консервы картинку от Масло и консервы'

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)
        cat_dir = media_root / 'categories'
        if not cat_dir.exists():
            self.stdout.write(self.style.WARNING('Папка media/categories не найдена.'))
            return

        for f in cat_dir.iterdir():
            if f.is_file() and 'maslo' in f.name.lower() and 'konservy' in f.name.lower():
                cat = Category.objects.filter(slug='konservy').first()
                if not cat:
                    self.stdout.write(self.style.WARNING('Категория Консервы не найдена.'))
                    return
                cat.image = f'categories/{f.name}'
                cat.save(update_fields=['image'])
                self.stdout.write(self.style.SUCCESS(f'Консервы: установлено изображение {f.name}'))
                return

        self.stdout.write(self.style.WARNING('Файл maslo-konservy.* не найден в media/categories/. Запустите update_category_images после копирования maslo-konservy.png в media/categories_upload/.'))
