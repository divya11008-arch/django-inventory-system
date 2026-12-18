from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_index_view, name='index'),
    path('inventory/', views.inventory_report_view, name='inventory'),
    path('purchases/', views.purchases_report_view, name='purchases'),
    path('sales/', views.sales_report_view, name='sales'),
    path('profit-summary/', views.profit_summary_report_view, name='profit_summary'),
    path('stock-movement/', views.stock_movement_report_view, name='stock_movement'),
    path('suppliers/', views.supplier_report_view, name='suppliers'),
]
