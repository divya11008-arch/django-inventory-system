from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.product_list_view, name='list'),
    path('create/', views.product_create_view, name='create'),
    path('<int:pk>/', views.product_detail_view, name='detail'),
    path('<int:pk>/edit/', views.product_edit_view, name='edit'),
    path('<int:pk>/delete/', views.product_delete_view, name='delete'),
    path('export/csv/', views.product_export_csv_view, name='export_csv'),
    path('api/<int:pk>/lookup/', views.product_api_lookup, name='api_lookup'),
]
