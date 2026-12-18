"""
URL configuration for Inventory Management System.
"""

from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', lambda request: redirect('dashboard:index'), name='root'),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('dashboard/', include('dashboard.urls', namespace='dashboard')),
    path('categories/', include('categories.urls', namespace='categories')),
    path('suppliers/', include('suppliers.urls', namespace='suppliers')),
    path('products/', include('products.urls', namespace='products')),
    path('purchases/', include('purchases.urls', namespace='purchases')),
    path('sales/', include('sales.urls', namespace='sales')),
    path('inventory/', include('inventory.urls', namespace='inventory')),
    path('reports/', include('reports.urls', namespace='reports')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

handler404 = 'dashboard.views.error_404_view'
handler500 = 'dashboard.views.error_500_view'
