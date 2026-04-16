# Generated manually — примеры данных по продуктам

from decimal import Decimal
from django.db import migrations


def fill_nutrition_examples(apps, schema_editor):
    Product = apps.get_model('store', 'Product')
    # Сахар — только БЖУ и калории на 100 г
    for p in Product.objects.filter(slug__icontains='sahar'):
        p.calories_per_100g = Decimal('398')
        p.carbs_per_100g = Decimal('99.8')
        p.protein_per_100g = Decimal('0')
        p.fat_per_100g = Decimal('0')
        p.shelf_life = '24 месяца'
        p.save()
        break
    # Йогурт — состав, БЖУ, срок
    for p in Product.objects.filter(name__icontains='Йогурт'):
        p.calories_per_100g = Decimal('66')
        p.protein_per_100g = Decimal('5')
        p.fat_per_100g = Decimal('3.2')
        p.carbs_per_100g = Decimal('3.5')
        p.composition = 'молоко нормализованное, закваска молочнокислых культур'
        p.shelf_life = '14 дней'
        p.save()
        break
    # Молоко
    for p in Product.objects.filter(name__icontains='Молоко').exclude(name__icontains='сух'):
        p.calories_per_100g = Decimal('60')
        p.protein_per_100g = Decimal('3')
        p.fat_per_100g = Decimal('3.2')
        p.carbs_per_100g = Decimal('4.7')
        p.composition = 'молоко цельное'
        p.shelf_life = '5 дней'
        p.save()
        break
    # Кефир
    for p in Product.objects.filter(name__icontains='Кефир'):
        p.calories_per_100g = Decimal('40')
        p.protein_per_100g = Decimal('2.8')
        p.fat_per_100g = Decimal('1')
        p.carbs_per_100g = Decimal('4')
        p.composition = 'молоко, закваска на кефирных грибках'
        p.shelf_life = '7 дней'
        p.save()
        break
    # Сливки
    for p in Product.objects.filter(name__icontains='Сливки'):
        p.calories_per_100g = Decimal('322')
        p.protein_per_100g = Decimal('2.5')
        p.fat_per_100g = Decimal('33')
        p.carbs_per_100g = Decimal('3')
        p.composition = 'сливки нормализованные'
        p.shelf_life = '5 дней'
        p.save()
        break


def reverse_empty(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0007_product_nutrition'),
    ]

    operations = [
        migrations.RunPython(fill_nutrition_examples, reverse_empty),
    ]
