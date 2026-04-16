"""
Модели приложения store — «Свежий Рынок»
"""

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify


class Customer(AbstractUser):
    """Расширенная модель пользователя — клиент магазина."""
    phone = models.CharField('Телефон', max_length=20, blank=True)
    address = models.TextField('Адрес доставки', blank=True)

    class Meta:
        verbose_name = 'Покупатель'
        verbose_name_plural = 'Покупатели'

    def __str__(self):
        return self.get_full_name() or self.username


class Category(models.Model):
    """Категория товаров."""
    name = models.CharField('Название', max_length=100)
    slug = models.SlugField(unique=True, max_length=100)
    description = models.TextField('Описание', blank=True)
    image = models.ImageField('Изображение', upload_to='categories/', blank=True, null=True)
    order = models.PositiveIntegerField('Порядок сортировки', default=0)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    """Товар магазина."""
    UNIT_CHOICES = [
        ('kg', 'кг'),
        ('g', 'г'),
        ('pcs', 'шт'),
        ('l', 'л'),
        ('ml', 'мл'),
    ]

    name = models.CharField('Название', max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name='Категория'
    )
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    weight = models.DecimalField(
        'Вес/количество',
        max_digits=10,
        decimal_places=2,
        default=1,
        help_text='Для весовых товаров — 1 (цена за кг). Для штучных — количество в упаковке.'
    )
    unit = models.CharField('Единица измерения', max_length=5, choices=UNIT_CHOICES, default='kg')
    discount = models.PositiveIntegerField('Скидка %', default=0)
    stock = models.PositiveIntegerField('Наличие на складе', default=0)
    image = models.ImageField('Изображение', upload_to='products/', blank=True, null=True)
    description = models.TextField('Описание', blank=True)
    # Пищевая ценность на 100 г (опционально)
    calories_per_100g = models.DecimalField('Ккал на 100 г', max_digits=6, decimal_places=1, null=True, blank=True)
    protein_per_100g = models.DecimalField('Белки г/100 г', max_digits=5, decimal_places=1, null=True, blank=True)
    fat_per_100g = models.DecimalField('Жиры г/100 г', max_digits=5, decimal_places=1, null=True, blank=True)
    carbs_per_100g = models.DecimalField('Углеводы г/100 г', max_digits=5, decimal_places=1, null=True, blank=True)
    composition = models.TextField('Состав', blank=True, help_text='Пример: молоко, клубника, сахар')
    shelf_life = models.CharField('Срок годности', max_length=100, blank=True, help_text='Например: 14 дней, 12 месяцев')
    is_available = models.BooleanField('Доступен к заказу', default=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['category', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def get_price_with_discount(self):
        """Цена со скидкой."""
        if self.discount:
            return self.price * (100 - self.discount) / 100
        return self.price

    def get_unit_display_full(self):
        """Полное отображение единицы измерения."""
        return dict(self.UNIT_CHOICES).get(self.unit, self.unit)


class Order(models.Model):
    """Заказ покупателя."""
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('paid', 'Оплачен'),
        ('processing', 'В обработке'),
        ('assembled', 'Собран'),
        ('shipped', 'Отправлен'),
        ('delivered', 'Доставлен'),
        ('completed', 'Выполнен'),
        ('cancelled', 'Отменён'),
    ]
    PAYMENT_CHOICES = [
        ('cash', 'Наличными при получении'),
        ('card', 'Картой онлайн'),
        ('sbp', 'Через СБП'),
    ]
    DELIVERY_CHOICES = [
        ('delivery', 'Доставка'),
        ('pickup', 'Самовывоз'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Покупатель',
        null=True,
        blank=True
    )
    session_key = models.CharField('Ключ сессии', max_length=40, blank=True)
    first_name = models.CharField('Имя', max_length=100)
    last_name = models.CharField('Фамилия', max_length=100)
    email = models.EmailField('Email')
    phone = models.CharField('Телефон', max_length=20)
    address = models.TextField('Адрес доставки')
    payment_method = models.CharField(
        'Способ оплаты',
        max_length=10,
        choices=PAYMENT_CHOICES,
        default='cash'
    )
    delivery_method = models.CharField(
        'Способ получения',
        max_length=10,
        choices=DELIVERY_CHOICES,
        default='delivery'
    )
    delivery_date = models.DateField('Дата доставки', null=True, blank=True)
    delivery_time_slot = models.CharField('Время доставки', max_length=50, blank=True)
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=STATUS_CHOICES,
        default='new'
    )
    comment = models.TextField('Комментарий к заказу', blank=True)
    subtotal = models.DecimalField('Сумма товаров', max_digits=12, decimal_places=2, default=0)
    delivery_cost = models.DecimalField('Доставка', max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField('Итого', max_digits=12, decimal_places=2, default=0)
    payment_reference = models.CharField('Платежный ID', max_length=64, blank=True)
    sbp_expires_at = models.DateTimeField('СБП истекает', null=True, blank=True)
    paid_at = models.DateTimeField('Оплачен', null=True, blank=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ #{self.id} от {self.created_at.strftime("%d.%m.%Y")}'


class OrderItem(models.Model):
    """Позиция в заказе."""
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Заказ'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        verbose_name='Товар'
    )
    quantity = models.DecimalField('Количество', max_digits=10, decimal_places=2)
    price = models.DecimalField('Цена за единицу', max_digits=10, decimal_places=2)
    total = models.DecimalField('Сумма', max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.product.name} x {self.quantity}'


class UserCartItem(models.Model):
    """Корзина пользователя (для синхронизации сайт + приложение)."""
    user = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='cart_items',
        verbose_name='Пользователь'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        verbose_name='Товар'
    )
    quantity = models.DecimalField('Количество', max_digits=10, decimal_places=2, default=1)

    class Meta:
        verbose_name = 'Позиция корзины'
        verbose_name_plural = 'Корзина пользователя'
        unique_together = [['user', 'product']]

    def __str__(self):
        return f'{self.user} — {self.product.name} x {self.quantity}'


class Subscriber(models.Model):
    """Подписчик на рассылку."""
    email = models.EmailField('Email', unique=True)
    created_at = models.DateTimeField('Дата подписки', auto_now_add=True)

    class Meta:
        verbose_name = 'Подписчик'
        verbose_name_plural = 'Подписчики'

    def __str__(self):
        return self.email


class ProductReview(models.Model):
    """Отзыв о товаре."""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Товар'
    )
    author_name = models.CharField('Имя', max_length=100)
    rating = models.PositiveSmallIntegerField('Оценка', choices=[(i, str(i)) for i in range(1, 6)], default=5)
    text = models.TextField('Текст отзыва')
    created_at = models.DateTimeField('Дата', auto_now_add=True)
    is_moderated = models.BooleanField('Проверен', default=False)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.author_name} — {self.product.name}'


class CallbackRequest(models.Model):
    """Заявка на обратный звонок."""
    name = models.CharField('Имя', max_length=100)
    phone = models.CharField('Телефон', max_length=20)
    created_at = models.DateTimeField('Дата', auto_now_add=True)
    is_processed = models.BooleanField('Обработано', default=False)

    class Meta:
        verbose_name = 'Заявка на звонок'
        verbose_name_plural = 'Заявки на звонок'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} — {self.phone}'


class News(models.Model):
    """Новость магазина."""
    title = models.CharField('Заголовок', max_length=200)
    slug = models.SlugField(unique=True, max_length=200, blank=True)
    excerpt = models.CharField('Краткое описание', max_length=300)
    text = models.TextField('Текст')
    created_at = models.DateTimeField('Дата', auto_now_add=True)
    is_published = models.BooleanField('Опубликовано', default=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = 'Новость'
        verbose_name_plural = 'Новости'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Banner(models.Model):
    """Промо-баннер на главной."""
    title = models.CharField('Заголовок', max_length=100)
    image = models.ImageField('Изображение', upload_to='banners/', blank=True, null=True)
    link = models.URLField('Ссылка', blank=True)
    order = models.PositiveIntegerField('Порядок', default=0)
    is_active = models.BooleanField('Активен', default=True)

    class Meta:
        verbose_name = 'Баннер'
        verbose_name_plural = 'Баннеры'
        ordering = ['order']

    def __str__(self):
        return self.title
