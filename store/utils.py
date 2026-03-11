"""
Вспомогательные функции store — «Свежий Рынок».
"""

from django.core.mail import send_mail
from django.conf import settings


def send_order_notification(order):
    """
    Отправить email администратору о новом заказе.
    """
    admin_email = getattr(settings, 'ADMIN_EMAIL', None)
    if not admin_email:
        return
    subject = f'Новый заказ #{order.id} — Свежий Рынок'
    lines = [
        f'Получен новый заказ #{order.id}',
        '',
        f'Покупатель: {order.first_name} {order.last_name}',
        f'Email: {order.email}',
        f'Телефон: {order.phone}',
        f'Адрес: {order.address or "—"}',
        f'Сумма: {order.total} ₽',
        f'Статус: {order.status}',
        '',
        'Товары:',
    ]
    for item in order.items.select_related('product').all():
        lines.append(f'  - {item.product.name} x {item.quantity} = {item.total} ₽')
    body = '\n'.join(lines)
    try:
        send_mail(
            subject,
            body,
            None,
            [admin_email],
            fail_silently=True,
        )
    except Exception:
        pass
