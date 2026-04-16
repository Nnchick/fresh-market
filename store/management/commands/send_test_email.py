"""
Проверка SMTP: видит ли Django ваши настройки и уходит ли письмо.
Запуск: python manage.py send_test_email ваш@email.ru
"""
from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Отправить тестовое письмо и показать активные настройки почты.'

    def add_arguments(self, parser):
        parser.add_argument(
            'to',
            nargs='?',
            default=None,
            help='Адрес получателя (по умолчанию — ADMIN_EMAIL)',
        )

    def handle(self, *args, **options):
        to = (options['to'] or '').strip() or getattr(settings, 'ADMIN_EMAIL', '') or 'test@example.com'

        self.stdout.write('--- Текущие настройки ---')
        self.stdout.write(f'  EMAIL_BACKEND = {settings.EMAIL_BACKEND}')
        host = getattr(settings, 'EMAIL_HOST', '') or ''
        self.stdout.write(f'  EMAIL_HOST      = {host!r}')
        if not host:
            self.stdout.write(
                self.style.WARNING(
                    '  EMAIL_HOST пустой — используется консоль, письма в ящик НЕ идут.\n'
                    '  Создайте файл food_store/.env (см. env.example) или задайте переменные окружения.'
                )
            )
        else:
            self.stdout.write(f'  EMAIL_PORT      = {settings.EMAIL_PORT}')
            self.stdout.write(f'  EMAIL_USE_TLS   = {settings.EMAIL_USE_TLS}')
            self.stdout.write(f'  EMAIL_USE_SSL   = {settings.EMAIL_USE_SSL}')
            user = getattr(settings, 'EMAIL_HOST_USER', '')
            self.stdout.write(f'  EMAIL_HOST_USER = {user!r}')
            pwd = getattr(settings, 'EMAIL_HOST_PASSWORD', '') or ''
            self.stdout.write(f'  EMAIL_HOST_PASSWORD = {"(задан)" if pwd else "(пусто — SMTP не авторизуется)"}')
        self.stdout.write(f'  DEFAULT_FROM_EMAIL = {settings.DEFAULT_FROM_EMAIL!r}')
        self.stdout.write(f'  Отправка теста на: {to}')
        self.stdout.write('---')

        try:
            send_mail(
                subject='Тест почты — Свежий Рынок',
                message=(
                    'Если вы получили это письмо, SMTP настроен правильно.\n'
                    'Сброс пароля с сайта тоже сможет уходить на почту.'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[to],
                fail_silently=False,
            )
            if 'console' in settings.EMAIL_BACKEND:
                self.stdout.write(
                    self.style.WARNING(
                        'Готово: письмо НЕ ушло в интернет — выведено в консоль (см. выше). '
                        'Задайте EMAIL_HOST в .env для реальной почты.'
                    )
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Готово: письмо передано на {to}. Проверьте «Входящие» и «Спам».'
                    )
                )
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f'Ошибка отправки: {exc}'))
            self.stdout.write(
                'Подсказки: для Яндекс часто нужны порт 465, EMAIL_USE_SSL=true, '
                'EMAIL_USE_TLS=false и пароль приложения из настроек почты.'
            )
