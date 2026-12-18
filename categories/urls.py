from django.urls import path
from . import views

app_name = 'categories'

urlpatterns = [
    path('', views.category_list_view, name='list'),
    path('create/', views.category_create_view, name='create'),
    path('<int:pk>/edit/', views.category_edit_view, name='edit'),
    path('<int:pk>/delete/', views.category_delete_view, name='delete'),
]
