"""
Настройки для production (Docker, деплой).
Использование: DJANGO_SETTINGS_MODULE=food_store.settings_production
"""

import os
from .settings import *

DEBUG = os.environ.get('DEBUG', '0') == '1'
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'change-me-in-production')
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'freshmarket'),
        'USER': os.environ.get('POSTGRES_USER', 'freshmarket'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'freshmarket'),
        'HOST': os.environ.get('POSTGRES_HOST', 'db'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}

STATIC_ROOT = BASE_DIR / 'staticfiles'
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
