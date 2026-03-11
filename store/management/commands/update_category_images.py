"""
Обновляет изображения категорий.
Поместите 7 PNG/JPEG в папку food_store/media/categories_upload/ с именами:
  ovoschi-frukty.png   - Овощи и фрукты
  molochka.png        - Молочка
  myaso.png           - Мясо
  napitki.png         - Напитки
  hleb.png            - Хлеб и выпечка
  maslo.png           - Масло
  konservy.png        - Консервы

Затем: python manage.py update_category_images
"""

import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.files import File
from store.models import Category

UPLOAD_DIR = 'categories_upload'
CATEGORY_FILES = {
    'ovoschi-frukty': 'ovoschi-frukty.png',
    'molochka': 'molochka.png',
    'myaso': 'myaso.png',
    'napitki': 'napitki.png',
    'hleb': 'hleb.png',
    'maslo': 'maslo.png',
    'konservy': 'konservy.png',
}

# поддерживаем разные расширения
EXTENSIONS = ('.png', '.jpg', '.jpeg', '.webp')


# порядок по номерам (1=овощи, 2=молочка, ...)
ORDER = ['ovoschi-frukty', 'molochka', 'myaso', 'napitki', 'hleb', 'maslo', 'konservy']


class Command(BaseCommand):
    help = 'Обновляет изображения категорий из папки media/categories_upload/'

    def add_arguments(self, parser):
        parser.add_argument(
            '--from-dir',
            type=str,
            default=None,
            help='Папка с изображениями (если не media/categories_upload)',
        )

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)
        custom_dir = options.get('from_dir')
        upload_dir = Path(custom_dir) if custom_dir else media_root / UPLOAD_DIR
        categories_dir = media_root / 'categories'

        if not upload_dir.exists():
            if not custom_dir:
                upload_dir.mkdir(parents=True, exist_ok=True)
                self.stdout.write(self.style.WARNING(
                    f'Создана папка {upload_dir}. Поместите туда изображения и запустите команду снова.'
                ))
            else:
                self.stdout.write(self.style.ERROR(f'Папка не найдена: {upload_dir}'))
            self._print_instructions()
            return

        categories_dir = media_root / 'categories'
        categories_dir.mkdir(parents=True, exist_ok=True)
        updated = 0

        for i, slug in enumerate(ORDER):
            default_filename = CATEGORY_FILES[slug]
            try:
                cat = Category.objects.get(slug=slug)
            except Category.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Категория не найдена: {slug}'))
                continue

            # ищем файл (с разными именами и расширениями)
            source = None
            base = default_filename.rsplit('.', 1)[0]
            num = i + 1
            candidates = [
                upload_dir / default_filename,
                upload_dir / f'{slug}.png.png',
                upload_dir / f'{slug}.png.jpg',
                upload_dir / f'{base}.png.png',
                upload_dir / f'{base}.png.jpg',
            ]
            if slug == 'konservy':
                for ext in EXTENSIONS:
                    candidates.append(upload_dir / f'maslo-konservy{ext}')
                    candidates.append(upload_dir / f'maslo-konservy.png{ext}')
            for ext in EXTENSIONS:
                candidates.extend([
                    upload_dir / f'{base}{ext}',
                    upload_dir / f'{slug}{ext}',
                    upload_dir / f'{num}{ext}',
                ])
            for p in candidates:
                if p.exists():
                    source = p
                    break

            if not source or not source.exists():
                # fallback: любой файл, начинающийся с slug или номера
                for f in upload_dir.iterdir():
                    if f.is_file() and f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'):
                        stem = f.stem.lower()
                        if stem == slug or stem == base or stem == str(num) or stem.startswith(f'{slug}.') or stem.startswith(f'{num}.'):
                            source = f
                            break

            if not source or not source.exists():
                self.stdout.write(self.style.WARNING(f'Файл не найден для {cat.name}: ожидается {default_filename} или {slug}.png'))
                continue

            dest_name = f'{slug}{source.suffix}'
            dest_path = categories_dir / dest_name
            shutil.copy2(source, dest_path)

            with open(dest_path, 'rb') as f:
                cat.image.save(dest_name, File(f), save=True)

            updated += 1
            self.stdout.write(self.style.SUCCESS(f'  {cat.name} -> categories/{dest_name}'))

        self.stdout.write(self.style.SUCCESS(f'\nОбновлено: {updated} категорий.'))
        if updated < 6:
            self._print_instructions()

    def _print_instructions(self):
        self.stdout.write('\nОжидаемые файлы в media/categories_upload/:')
        for slug, fname in CATEGORY_FILES.items():
            self.stdout.write(f'  {fname}')
