# Свежий Рынок — Веб-сайт продовольственного магазина

Дипломная работа: «Разработка веб-сайта продовольственного магазина средствами языка Python».

## Технологический стек

- **Python** 3.11+
- **Django** 5.1
- **База данных**: SQLite (разработка) / PostgreSQL (production)
- **Frontend**: HTML5, CSS3, Bootstrap 5.3, JavaScript
- **Дополнительно**: Django ORM, Django Admin, django-crispy-forms, Pillow

## Структура проекта

```
food_store/
├── food_store/          # Конфигурация Django
│   ├── settings.py
│   ├── urls.py
│   └── ...
├── store/               # Приложение магазина
│   ├── models.py        # Category, Product, Order, OrderItem, Customer
│   ├── views.py
│   ├── forms.py
│   ├── admin.py
│   └── ...
├── static/              # CSS, JS
├── media/               # Загружаемые файлы (фото товаров)
├── templates/           # HTML-шаблоны
├── manage.py
├── requirements.txt
└── README.md
```

## Установка и запуск

### 1. Создание виртуального окружения (рекомендуется)

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# или
source venv/bin/activate       # Linux/macOS
```

### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 3. Миграции базы данных

```bash
python manage.py migrate
```

### 4. Создание суперпользователя (админ-панель)

```bash
python manage.py createsuperuser
```

### 5. Запуск сервера

```bash
python manage.py runserver 8001
```

Сайт будет доступен по адресу: http://127.0.0.1:8001/

Админ-панель: http://127.0.0.1:8001/admin/

## Функциональные возможности

1. **Главная страница** — слайдер акций, популярные товары, категории
2. **Каталог** — фильтры по категории, цене, сроку годности, весу/штукам; поиск
3. **Корзина** — сессионная, сохранение для авторизованных
4. **Оформление заказа** — форма с адресом, телефоном, способом оплаты
5. **Личный кабинет** — регистрация, вход, история заказов
6. **Админ-панель** — управление товарами, категориями, заказами; подсветка срока годности

## Добавление тестовых данных

### Вариант 1: Команда (быстрый старт)

```bash
python manage.py load_sample_data
```

Создаёт категории (Молочка, Мясо, Овощи и фрукты, Бакалея) и 10 тестовых товаров.

### Вариант 2: Через админку

После создания суперпользователя зайдите в админку и добавьте категории и товары вручную.

## Production (PostgreSQL)

В `settings.py` замените конфигурацию БД:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'freshmarket_db',
        'USER': 'user',
        'PASSWORD': 'password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

---

© 2025 Свежий Рынок. Дипломный проект.
