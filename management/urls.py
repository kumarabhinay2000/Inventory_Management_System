from django.urls import path
from . import views

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('add/', views.product_create, name='product_create'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('update/<int:pk>/', views.product_update, name='product_update'),
    path('delete/<int:pk>/', views.product_delete, name='product_delete'),
    path('bulk-delete/', views.bulk_delete, name='bulk_delete'),
    path('report/', views.report, name='report'),
    path('export-csv/', views.export_products_csv, name='export_csv'),
    path('chart-data/', views.chart_data, name='chart_data'),
]