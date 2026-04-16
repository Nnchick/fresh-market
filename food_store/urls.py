"""
URL configuration for food_store project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

handler400 = 'store.views.bad_request'
handler403 = 'store.views.permission_denied'
handler404 = 'store.views.page_not_found'
handler500 = 'store.views.server_error'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('store.api_urls')),
    path('', include('store.urls')),
]

# Раздача медиа (картинки товаров и категорий) — и в DEBUG, и в production,
# чтобы приложение всегда могло загружать изображения из папок media/products и media/categories
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
