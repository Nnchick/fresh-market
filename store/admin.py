"""
Настройка админ-панели «Свежий Рынок».
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.http import HttpResponse
from django.utils import timezone
from .models import Customer, Category, Product, Order, OrderItem, Subscriber, ProductReview, CallbackRequest, News, Banner


@admin.register(Customer)
class CustomerAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'phone', 'is_staff']
    list_filter = ['is_staff', 'is_superuser', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'phone']
    ordering = ['username']
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (None, {'fields': ('email', 'phone', 'address')}),
    )
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Дополнительно', {'fields': ('phone', 'address')}),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'order', 'product_count']
    list_editable = ['order']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']

    def product_count(self, obj):
        return obj.products.count()

    product_count.short_description = 'Товаров'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'image_thumbnail',
        'name',
        'category',
        'price',
        'discount',
        'unit_display',
        'stock',
        'is_available',
    ]
    list_filter = ['category', 'is_available', 'unit']
    list_editable = ['price', 'discount', 'stock', 'is_available']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['category', 'name']

    def image_thumbnail(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 50px; max-height: 50px; object-fit: cover;" />',
                obj.image.url
            )
        return '—'

    image_thumbnail.short_description = 'Фото'

    def unit_display(self, obj):
        return obj.get_unit_display_full()

    unit_display.short_description = 'Ед. изм.'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product', 'quantity', 'price', 'total']


def export_orders_csv(modeladmin, request, queryset):
    import csv
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="orders_{timezone.now().strftime("%Y%m%d_%H%M")}.csv"'
    response.write('\ufeff')
    w = csv.writer(response, delimiter=';')
    w.writerow(['ID', 'Дата', 'Имя', 'Фамилия', 'Email', 'Телефон', 'Адрес', 'Сумма', 'Статус', 'Оплата'])
    for o in queryset.order_by('-created_at'):
        w.writerow([o.id, o.created_at.strftime('%d.%m.%Y %H:%M'), o.first_name, o.last_name, o.email, o.phone, o.address or '', o.total, o.status, o.get_payment_method_display()])
    return response
export_orders_csv.short_description = 'Экспорт выбранных заказов в CSV'


def set_status_paid(modeladmin, request, queryset):
    queryset.update(status='paid', paid_at=timezone.now())
set_status_paid.short_description = 'Поставить статус: Оплачен'


def set_status_processing(modeladmin, request, queryset):
    queryset.update(status='processing')
set_status_processing.short_description = 'Поставить статус: В обработке'


def set_status_assembled(modeladmin, request, queryset):
    queryset.update(status='assembled')
set_status_assembled.short_description = 'Поставить статус: Собран'


def set_status_shipped(modeladmin, request, queryset):
    queryset.update(status='shipped')
set_status_shipped.short_description = 'Поставить статус: Отправлен'


def set_status_delivered(modeladmin, request, queryset):
    queryset.update(status='delivered')
set_status_delivered.short_description = 'Поставить статус: Доставлен'


def set_status_completed(modeladmin, request, queryset):
    queryset.update(status='completed')
set_status_completed.short_description = 'Поставить статус: Выполнен'


def set_status_cancelled(modeladmin, request, queryset):
    queryset.update(status='cancelled')
set_status_cancelled.short_description = 'Поставить статус: Отменён'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'created_at',
        'customer_display',
        'phone',
        'total',
        'delivery_method',
        'payment_method_display',
        'status',
    ]
    list_filter = ['status', 'payment_method', 'delivery_method', 'created_at']
    search_fields = ['first_name', 'last_name', 'email', 'phone', 'address']
    readonly_fields = ['created_at', 'subtotal', 'delivery_cost', 'total', 'payment_reference', 'sbp_expires_at', 'paid_at']
    inlines = [OrderItemInline]
    list_editable = ['status']
    actions = [
        export_orders_csv,
        set_status_paid,
        set_status_processing,
        set_status_assembled,
        set_status_shipped,
        set_status_delivered,
        set_status_completed,
        set_status_cancelled,
    ]

    def customer_display(self, obj):
        if obj.customer:
            return obj.customer.get_full_name() or obj.customer.username
        return f'{obj.first_name} {obj.last_name}'

    customer_display.short_description = 'Покупатель'

    def payment_method_display(self, obj):
        return dict(Order.PAYMENT_CHOICES).get(obj.payment_method, obj.payment_method)

    payment_method_display.short_description = 'Оплата'


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ['email', 'created_at']
    search_fields = ['email']


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['author_name', 'product', 'rating', 'is_moderated', 'created_at']
    list_filter = ['is_moderated', 'rating']
    list_editable = ['is_moderated']
    search_fields = ['author_name', 'text']


@admin.register(CallbackRequest)
class CallbackRequestAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'created_at', 'is_processed']
    list_filter = ['is_processed']
    list_editable = ['is_processed']
    search_fields = ['name', 'phone']


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ['title', 'created_at', 'is_published']
    list_editable = ['is_published']
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ['title', 'excerpt']


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'order', 'is_active']
    list_editable = ['is_active']


admin.site.site_header = 'Свежий Рынок — Администрирование'
admin.site.site_title = 'Свежий Рынок'
admin.site.index_title = 'Панель управления магазином'
