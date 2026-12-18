from django.urls import path
from . import views

app_name = 'purchases'

urlpatterns = [
    path('', views.purchase_list_view, name='list'),
    path('create/', views.purchase_create_view, name='create'),
    path('<int:pk>/', views.purchase_detail_view, name='detail'),
    path('<int:pk>/invoice/', views.purchase_invoice_view, name='invoice'),
    path('<int:pk>/cancel/', views.purchase_cancel_view, name='cancel'),
    path('export/csv/', views.purchase_export_csv_view, name='export_csv'),
]
