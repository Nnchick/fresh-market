"""
Django settings for food_store project.
«Свежий Рынок» — Продовольственный магазин
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / '.env')
except ImportError:
    pass

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'freshmarket-local-dev-key-2026-very-long-random-string-change-in-production-1234567890',
)

DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'
IS_TESTING = 'test' in sys.argv

ALLOWED_HOSTS = [
    'localhost',
    '127.0.0.1',
    '192.168.0.82',
    '192.168.0.93',
    '10.40.166.250',
    '.onrender.com',
    'fresh-market-pkws.onrender.com',
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'rest_framework.authtoken',
    'crispy_forms',
    'crispy_bootstrap5',
    'store',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',  # по умолчанию; для защищённых эндпоинтов — IsAuthenticated
    ],
}

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'food_store.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.media',
                'store.context_processors.cart_context',
                'store.context_processors.favorites_context',
                'store.context_processors.recently_viewed_context',
                'store.context_processors.city_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'food_store.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# В Docker использовать PostgreSQL
if os.environ.get('POSTGRES_HOST'):
    DATABASES['default'] = {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'freshmarket'),
        'USER': os.environ.get('POSTGRES_USER', 'freshmarket'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'freshmarket'),
        'HOST': os.environ.get('POSTGRES_HOST'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

AUTH_USER_MODEL = 'store.Customer'

LANGUAGE_CODE = 'ru-ru'

TIME_ZONE = 'Europe/Moscow'

USE_I18N = True

USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = 'store:account'
LOGOUT_REDIRECT_URL = 'store:index'

CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'

SESSION_SAVE_EVERY_REQUEST = True

DELIVERY_COST = 250
FREE_DELIVERY_MIN = 1000

# Доставка по городам: {город: (стоимость, порог_бесплатно)}
CITY_DELIVERY = {
    'essentuki': (250, 1000),
    'pyatigorsk': (250, 1000),
    'kislovodsk': (300, 1000),
    'zheleznovodsk': (280, 1000),
    'mineralnye_vody': (350, 1000),
    'lermontov': (280, 1000),
    'georgievsk': (350, 1000),
    'stavropol': (400, 1000),
}

# Промокод (код: скидка в %)
PROMO_CODE = 'SALE10'
PROMO_DISCOUNT = 10

# --- Почта: сброс пароля и уведомления ---
# Локально без настроек письма не уходят — текст виден в консоли runserver.
# Для реальной отправки задайте переменные окружения (пример для Яндекс):
#   EMAIL_HOST=smtp.yandex.ru
#   EMAIL_PORT=465
#   EMAIL_USE_SSL=True
#   EMAIL_USE_TLS=False
#   EMAIL_HOST_USER=ваш@yandex.ru
#   EMAIL_HOST_PASSWORD=пароль_приложения_из_настроек_почты
#   DEFAULT_FROM_EMAIL=Свежий Рынок <ваш@yandex.ru>
EMAIL_HOST = os.environ.get('EMAIL_HOST', '').strip()
if EMAIL_HOST:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
    EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'true').lower() in ('1', 'true', 'yes')
    EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'false').lower() in ('1', 'true', 'yes')
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
    EMAIL_TIMEOUT = int(os.environ.get('EMAIL_TIMEOUT', '25'))
else:
    EMAIL_BACKEND = os.environ.get(
        'EMAIL_BACKEND',
        'django.core.mail.backends.console.EmailBackend',
    )

DEFAULT_FROM_EMAIL = os.environ.get(
    'DEFAULT_FROM_EMAIL',
    'Свежий Рынок <noreply@freshmarket.local>',
)
SERVER_EMAIL = DEFAULT_FROM_EMAIL
ADMIN_EMAIL = 'admin@freshmarket.ru'  # Куда слать уведомления о заказах

# Реальная онлайн-оплата картой через YooKassa
YOOKASSA_SHOP_ID = os.environ.get('YOOKASSA_SHOP_ID', '')
YOOKASSA_SECRET_KEY = os.environ.get('YOOKASSA_SECRET_KEY', '')
YOOKASSA_RETURN_URL = os.environ.get('YOOKASSA_RETURN_URL', '')

# Публичный URL для демо-QR (телефон и ноутбук в одной Wi-Fi сети).
# Если задан, используется при генерации ссылки в QR.
SBP_PUBLIC_BASE_URL = os.environ.get('SBP_PUBLIC_BASE_URL', 'http://10.40.166.250:8000')

# CORS: разрешить запросы с мобильного приложения и других источников
CORS_ALLOW_ALL_ORIGINS = True

# Базовые security-настройки для production (управляются через DEBUG/env)
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_SSL_REDIRECT = (not DEBUG) and (not IS_TESTING)
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
