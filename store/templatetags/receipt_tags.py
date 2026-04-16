"""Теги для отображения чека (скидки, промокод, суммы по строкам)."""
from decimal import Decimal

from django import template

register = template.Library()


@register.simple_tag
def order_lines_sum(order):
    """Сумма строк заказа (до распределения промокода по позициям)."""
    s = Decimal('0')
    for item in order.items.all():
        s += item.total
    return s


@register.simple_tag
def order_promo_amount(order):
    """Разница между суммой строк и subtotal — скидка по промокоду (если есть)."""
    items_sum = Decimal('0')
    for item in order.items.all():
        items_sum += item.total
    diff = items_sum - order.subtotal
    if diff > Decimal('0.005'):
        return diff.quantize(Decimal('0.01'))
    return None


@register.simple_tag
def line_list_price_total(item):
    """Сумма по строке по полной цене без скидки на товар."""
    return (item.product.price * item.quantity).quantize(Decimal('0.01'))


@register.filter
def has_product_discount(item):
    return item.product.discount and item.product.discount > 0
