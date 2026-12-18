from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.stock_overview_view, name='stock_overview'),
    path('adjustment/', views.stock_adjustment_view, name='stock_adjustment'),
    path('transactions/', views.stock_transactions_view, name='stock_transactions'),
    path('low-stock/', views.low_stock_view, name='low_stock'),
    path('export/stock-csv/', views.stock_export_csv_view, name='export_stock_csv'),
    path('export/transactions-csv/', views.stock_transactions_export_csv_view, name='export_transactions_csv'),
    path('settings/', views.settings_view, name='settings'),
]
