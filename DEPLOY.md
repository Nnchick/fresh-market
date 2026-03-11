# Деплой «Свежий Рынок»

## Docker (локально)

```bash
docker-compose up --build
```

Сайт: http://localhost:8001

При первом запуске создаётся суперпользователь вручную:
```bash
docker-compose exec web python manage.py createsuperuser
```

## Production

1. Скопируйте `.env.example` в `.env` и заполните.
2. Установите `DEBUG=0`, `ALLOWED_HOSTS` с вашим доменом.
3. Для PostgreSQL задайте переменные: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`.
4. Настройте SMTP для уведомлений о заказах: `ADMIN_EMAIL`, `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`.

## Запуск тестов

```bash
python manage.py test store.tests
```
