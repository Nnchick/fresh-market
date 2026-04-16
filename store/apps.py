from django.apps import AppConfig


class StoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'store'
    verbose_name = 'Магазин «Свежий Рынок»'

    def ready(self):
        from .signals import setup_signals
        setup_signals()
