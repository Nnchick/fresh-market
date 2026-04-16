# Заполняем доп. информацию (БЖУ, состав, срок годности) для всех товаров

from decimal import Decimal
from django.db import migrations


def get_nutrition_for_product(name, slug, category_name):
    """Возвращает (calories, protein, fat, carbs, composition, shelf_life) по названию/категории."""
    name_lower = (name or '').lower()
    slug_lower = (slug or '').lower()
    cat = (category_name or '').lower()

    # Молочка
    if 'ряженка' in name_lower or 'ryazhenka' in slug_lower:
        return (67, 2.9, 4.0, 4.2, 'молоко цельное, закваска термофильных молочнокислых микроорганизмов', '5 дней')
    if 'сыр' in name_lower and 'российский' in name_lower:
        return (364, 23.2, 29.5, 0.3, 'молоко коровье, соль, закваска, хлористый кальций', '21 день')
    if 'творог' in name_lower:
        return (159, 16.5, 9.0, 3.0, 'творог, молоко', '5 дней')
    if 'сметана' in name_lower:
        return (206, 2.8, 20.0, 3.2, 'сливки нормализованные, закваска', '14 дней')
    if 'масло сливочное' in name_lower or 'масло сливо' in name_lower:
        return (748, 0.5, 82.5, 0.8, 'сливки коровьего молока', '30 дней')
    if 'йогурт' in name_lower:
        return (66, 5.0, 3.2, 3.5, 'молоко нормализованное, закваска молочнокислых культур', '14 дней')
    if 'молоко' in name_lower and 'сух' not in name_lower:
        return (60, 3.0, 3.2, 4.7, 'молоко цельное', '5 дней')
    if 'кефир' in name_lower:
        return (40, 2.8, 1.0, 4.0, 'молоко, закваска на кефирных грибках', '7 дней')
    if 'сливки' in name_lower:
        return (322, 2.5, 33.0, 3.0, 'сливки нормализованные', '5 дней')

    # Мясо и птица
    if 'курин' in name_lower or 'грудка' in name_lower or 'окорочка' in name_lower:
        return (113, 23.6, 1.9, 0.4, 'курица охлаждённая', '2 дня')
    if 'говядин' in name_lower or 'вырезка' in name_lower:
        return (125, 20.0, 4.0, 0.0, 'говядина охлаждённая', '2 дня')
    if 'свин' in name_lower:
        return (242, 16.0, 21.0, 0.0, 'свинина охлаждённая', '2 дня')
    if 'фарш' in name_lower:
        return (185, 17.0, 12.0, 0.0, 'мясо говяжье', '1 день')
    if 'колбаса' in name_lower or 'докторская' in name_lower:
        return (257, 12.8, 22.2, 1.5, 'говядина, свинина, молоко, соль, специи', '7 дней')
    if 'бекон' in name_lower:
        return (541, 9.0, 55.0, 0.2, 'свинина, соль, специи', '14 дней')
    if 'пельмени' in name_lower:
        return (224, 11.5, 12.0, 20.0, 'мука, мясо, лук, соль, специи', '90 дней')

    # Овощи и фрукты
    if 'помидор' in name_lower:
        return (18, 0.9, 0.2, 3.9, 'помидоры свежие', '7 дней')
    if 'яблок' in name_lower:
        return (52, 0.3, 0.2, 13.8, 'яблоки свежие', '14 дней')
    if 'картофель' in name_lower:
        return (77, 2.0, 0.4, 17.0, 'картофель', '21 день')
    if 'огурец' in name_lower:
        return (15, 0.8, 0.1, 3.6, 'огурцы свежие', '7 дней')
    if 'морков' in name_lower:
        return (41, 0.9, 0.1, 9.6, 'морковь свежая', '14 дней')
    if 'банан' in name_lower:
        return (89, 1.1, 0.3, 22.8, 'бананы', '5 дней')
    if 'лук' in name_lower:
        return (40, 1.1, 0.1, 9.3, 'лук репчатый', '30 дней')
    if 'апельсин' in name_lower:
        return (47, 0.9, 0.1, 11.8, 'апельсины', '14 дней')
    if 'капуста' in name_lower:
        return (28, 1.8, 0.1, 5.8, 'капуста белокочанная', '14 дней')
    if 'виноград' in name_lower:
        return (69, 0.7, 0.2, 18.1, 'виноград свежий', '5 дней')
    if 'овощи ассорти' in name_lower or 'ассорти' in name_lower:
        return (45, 2.0, 0.3, 9.0, 'овощи замороженные (смесь)', '365 дней')

    # Крупы, макароны
    if 'рис' in name_lower:
        return (344, 6.7, 0.7, 78.9, 'рис шлифованный', '12 месяцев')
    if 'макарон' in name_lower or 'спагетти' in name_lower:
        return (337, 10.4, 1.1, 69.7, 'мука пшеничная в/с, вода', '12 месяцев')
    if 'гречк' in name_lower:
        return (313, 12.6, 3.3, 62.1, 'гречка ядрица', '12 месяцев')
    if 'овсянк' in name_lower or 'хлопья' in name_lower:
        return (342, 12.3, 6.2, 59.5, 'овсяные хлопья', '12 месяцев')

    # Масло, консервы
    if 'масло подсолнечное' in name_lower or 'подсолнечн' in name_lower:
        return (899, 0.0, 99.9, 0.0, 'масло подсолнечное рафинированное', '12 месяцев')
    if 'томатная паста' in name_lower or 'томатн' in name_lower:
        return (82, 4.8, 0.5, 16.7, 'томаты, соль', '12 месяцев')
    if 'горошек' in name_lower or 'горох' in name_lower:
        return (38, 2.4, 0.2, 6.8, 'горошек зелёный, вода, соль, сахар', '24 месяца')

    # Сахар, соль
    if 'сахар' in name_lower:
        return (398, 0.0, 0.0, 99.8, 'сахар-песок', '24 месяца')
    if 'соль' in name_lower:
        return (0, 0.0, 0.0, 0.0, 'соль поваренная пищевая', '24 месяца')

    # Хлеб и выпечка
    if 'хлеб' in name_lower and 'бородин' in name_lower:
        return (201, 6.8, 1.3, 40.9, 'мука ржаная, мука пшеничная, солод, патока, тмин', '3 дня')
    if 'хлеб' in name_lower:
        return (265, 7.4, 3.2, 50.2, 'мука пшеничная, вода, дрожжи, соль', '2 дня')
    if 'батон' in name_lower:
        return (262, 7.5, 2.9, 51.4, 'мука пшеничная, вода, дрожжи, масло, соль', '3 дня')
    if 'булочк' in name_lower or 'изюм' in name_lower:
        return (274, 7.2, 4.4, 52.0, 'мука, молоко, изюм, дрожжи, масло', '2 дня')
    if 'слойка' in name_lower:
        return (358, 5.8, 21.0, 31.0, 'мука, масло, яблоки, сахар, дрожжи', '2 дня')

    # Напитки
    if 'сок' in name_lower and 'апельсин' in name_lower:
        return (45, 0.7, 0.2, 10.4, 'сок апельсиновый концентрированный, вода', '12 месяцев')
    if 'вода' in name_lower and 'минеральн' in name_lower:
        return (0, 0.0, 0.0, 0.0, 'вода минеральная природная', '12 месяцев')
    if 'чай' in name_lower:
        return (1, 0.2, 0.0, 0.3, 'чай чёрный байховый', '24 месяца')
    if 'кофе' in name_lower:
        return (223, 14.0, 15.0, 0.0, 'кофе молотый', '12 месяцев')
    if 'компот' in name_lower:
        return (60, 0.3, 0.0, 14.5, 'вишня, вода, сахар', '12 месяцев')
    if 'квас' in name_lower:
        return (27, 0.2, 0.0, 5.2, 'вода, солод, мука, дрожжи, сахар', '5 дней')

    # Заморозка, готовая еда
    if 'пицца' in name_lower:
        return (221, 9.0, 8.5, 27.0, 'тесто, сыр, томатный соус, базилик', '90 дней')
    if 'блинчик' in name_lower:
        return (186, 6.5, 8.0, 21.0, 'мука, молоко, творог, яйцо, масло', '90 дней')
    if 'мороженое' in name_lower or 'пломбир' in name_lower:
        return (232, 3.7, 15.0, 20.0, 'молоко, сливки, сахар, ванилин', '90 дней')

    # Сладости
    if 'шоколад' in name_lower:
        return (550, 7.0, 35.0, 52.0, 'какао, сахар, молоко сухое, какао-масло', '12 месяцев')
    if 'печенье' in name_lower:
        return (437, 7.5, 16.0, 66.0, 'мука, масло, сахар, овсяные хлопья', '6 месяцев')
    if 'вафл' in name_lower:
        return (425, 8.0, 19.0, 54.0, 'мука, сахар, масло, крем', '6 месяцев')
    if 'мёд' in name_lower or 'мед' in name_lower:
        return (329, 0.8, 0.0, 81.5, 'мёд натуральный', '24 месяца')

    # Дефолты по категории
    if 'молоч' in cat or 'молок' in cat:
        return (80, 3.5, 3.5, 4.5, 'молочный продукт', '7 дней')
    if 'мяс' in cat or 'мясо' in cat:
        return (150, 18.0, 8.0, 0.0, 'мясо охлаждённое', '2 дня')
    if 'овощ' in cat or 'фрукт' in cat:
        return (45, 1.5, 0.2, 10.0, 'продукт растительного происхождения', '14 дней')
    if 'круп' in cat or 'макарон' in cat:
        return (330, 10.0, 1.5, 68.0, 'зерновой продукт', '12 месяцев')
    if 'напит' in cat:
        return (40, 0.3, 0.1, 9.0, 'напиток', '12 месяцев')
    if 'хлеб' in cat:
        return (260, 7.0, 3.0, 50.0, 'хлебобулочное изделие', '3 дня')
    if 'слад' in cat:
        return (400, 5.0, 15.0, 60.0, 'кондитерское изделие', '6 месяцев')
    if 'замороз' in cat:
        return (120, 6.0, 5.0, 12.0, 'замороженный продукт', '90 дней')

    return (100, 5.0, 5.0, 10.0, 'пищевой продукт', '12 месяцев')


def fill_all_products(apps, schema_editor):
    Product = apps.get_model('store', 'Product')
    Category = apps.get_model('store', 'Category')

    for p in Product.objects.select_related('category').all():
        if p.shelf_life and p.calories_per_100g is not None:
            continue  # уже заполнено
        cat_name = p.category.name if p.category_id else ''
        cal, prot, fat, carb, comp, shelf = get_nutrition_for_product(p.name, p.slug, cat_name)
        if p.calories_per_100g is None:
            p.calories_per_100g = Decimal(str(cal))
        if p.protein_per_100g is None:
            p.protein_per_100g = Decimal(str(prot))
        if p.fat_per_100g is None:
            p.fat_per_100g = Decimal(str(fat))
        if p.carbs_per_100g is None:
            p.carbs_per_100g = Decimal(str(carb))
        if not p.composition:
            p.composition = comp
        if not p.shelf_life:
            p.shelf_life = shelf
        p.save()


def reverse_empty(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0008_product_nutrition_examples'),
    ]

    operations = [
        migrations.RunPython(fill_all_products, reverse_empty),
    ]
