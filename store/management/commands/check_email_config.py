"""Проверка: загружен ли .env и готова ли почта к отправке."""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Показать, видит ли Django настройки SMTP из .env (пароль не выводится).'

    def handle(self, *args, **options):
        env_path = Path(settings.BASE_DIR) / '.env'
        self.stdout.write(f'Файл .env: {env_path} ({ "есть" if env_path.is_file() else "НЕ НАЙДЕН — создайте в папке food_store" })')

        host = getattr(settings, 'EMAIL_HOST', '') or ''
        pwd = getattr(settings, 'EMAIL_HOST_PASSWORD', '') or ''
        pwd_ok = bool(pwd.strip())

        self.stdout.write(f'EMAIL_BACKEND: {settings.EMAIL_BACKEND}')
        self.stdout.write(f'EMAIL_HOST:   {host!r}')
        self.stdout.write(f'EMAIL_HOST_USER: {getattr(settings, "EMAIL_HOST_USER", "")!r}')
        self.stdout.write(f'Пароль SMTP:  {"задан" if pwd_ok else "ПУСТО — вставьте пароль приложения Яндекса в .env"}')

        if host and pwd_ok and 'smtp' in settings.EMAIL_BACKEND:
            self.stdout.write(self.style.SUCCESS('Можно слать письма. Проверка: python manage.py send_test_email ваш@yandex.ru'))
        elif not env_path.is_file():
            self.stdout.write(self.style.WARNING('Скопируйте env.example в .env и заполните.'))
        elif not pwd_ok:
            self.stdout.write(self.style.WARNING('Откройте food_store/ШАГИ_ПОЧТА.txt — там 4 шага, пароль только вы вставляете.'))
