"""
Вспомогательные функции store — «Свежий Рынок».
"""

from django.core.mail import send_mail
from django.conf import settings


def send_order_notification(order):
    """
    Отправить email администратору и покупателю о новом заказе.
    """
    admin_email = getattr(settings, 'ADMIN_EMAIL', None)
    admin_subject = f'Новый заказ #{order.id} — Свежий Рынок'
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
        if admin_email:
            send_mail(
                admin_subject,
                body,
                None,
                [admin_email],
                fail_silently=True,
            )
        if order.email:
            customer_subject = f'Ваш заказ #{order.id} оформлен — Свежий Рынок'
            customer_lines = [
                f'Здравствуйте, {order.first_name}!',
                '',
                f'Ваш заказ #{order.id} успешно оформлен.',
                f'Сумма к оплате: {order.total} ₽',
                f'Время доставки: {order.delivery_time_slot or "В ближайшее время"}',
                '',
                'Состав заказа:',
            ]
            for item in order.items.select_related('product').all():
                customer_lines.append(f'  - {item.product.name} x {item.quantity} = {item.total} ₽')
            customer_lines += [
                '',
                'Если есть вопросы, ответьте на это письмо или свяжитесь с поддержкой:',
                'FreshMarketKMV@yandex.ru, +7 909 750 85 71',
            ]
            send_mail(
                customer_subject,
                '\n'.join(customer_lines),
                None,
                [order.email],
                fail_silently=True,
            )
    except Exception:
        pass
