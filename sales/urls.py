from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    path('', views.sale_list_view, name='list'),
    path('create/', views.sale_create_view, name='create'),
    path('<int:pk>/', views.sale_detail_view, name='detail'),
    path('<int:pk>/invoice/', views.sale_invoice_view, name='invoice'),
    path('<int:pk>/cancel/', views.sale_cancel_view, name='cancel'),
    path('export/csv/', views.sale_export_csv_view, name='export_csv'),
]
